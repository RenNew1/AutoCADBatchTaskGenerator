"""Batch orchestration core.

Flow (for each drawing):
  resume check -> back up source -> prepare open target/output per mode ->
  generate run SCR -> invoke accoreconsole -> parse LISP status markers ->
  record result.
Supports concurrency (one independent accoreconsole process per file),
per-file error isolation, and resume from checkpoint.
"""

from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from . import accore, backup, discovery, scriptgen
from .config import Config
from .modules import Module
from .report import FileOutcome, Reporter
from .resume import ResumeState
from .status import parse_acb_status


class Orchestrator:
    def __init__(
        self,
        cfg: Config,
        module: Module,
        extra_params: dict[str, Any] | None = None,
        log_handlers: list | None = None,
        cancel_event=None,
    ):
        self.cfg = cfg
        self.module = module
        self.extra_params = extra_params or {}
        # cancel_event: threading.Event; when set, stop further processing between files (for GUI stop)
        self.cancel_event = cancel_event

        self.exe = accore.find_accoreconsole(cfg.accoreconsole_path or None)
        if self.exe is None:
            raise FileNotFoundError(
                "accoreconsole.exe not found; please set its absolute path explicitly in "
                "accoreconsole_path in config/settings.json."
            )
        ver = accore.detect_version(self.exe)
        if ver is not None and ver < cfg.min_acad_version:
            raise RuntimeError(
                f"accoreconsole version {ver} is below the minimum required "
                f"{cfg.min_acad_version} (hard requirement, doc 4.1)."
            )

        self.common_lsp = cfg.script_dir / "acb-common.lsp"
        self.module_lsps = [cfg.script_dir / f for f in module.lisp]
        self.mcfg = cfg.module_config(module.config_name) if module.config_name else {}

        self.reporter = Reporter(cfg.log_path, module.id, extra_handlers=log_handlers)
        self.state = ResumeState(cfg.log_path, module.id)
        # Temp directory for per-file generated scripts
        self.run_dir = cfg.log_path / ".run" / module.id
        self.run_dir.mkdir(parents=True, exist_ok=True)
        # Directory for detailed LISP-side logs
        self.lisp_log_dir = cfg.log_path / "lisp" / module.id
        self.lisp_log_dir.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------
    def _prepare(self, job: discovery.Job) -> tuple[Path, dict[str, Any]]:
        """Prepare the target file accoreconsole opens per mode, and assemble module parameters.

        Returns (target_drawing, params).
        """
        mode = self.module.mode
        out_suffix = self.module.out_suffix

        # Output drawing path (mirrors the relative structure)
        out_drawing = backup.output_path_for(job.rel, self.cfg.output_path, out_suffix)

        params: dict[str, Any] = {
            "MODULE": self.module.id,
            "SOURCE": str(job.source).replace("\\", "/"),
            "REL": job.key,
            "OUTPUT": str(out_drawing).replace("\\", "/"),
            "OUTPUT_DIR": str(self.cfg.output_path).replace("\\", "/"),
            "MODE": mode,
        }
        # Merge module config with run-time extra parameters
        params.update({k.upper(): v for k, v in self.mcfg.items()})
        params.update({k.upper(): v for k, v in self.extra_params.items()})
        # Module injects per-drawing parameters (e.g. matching titleblock data from Excel)
        if self.module.param_hook:
            injected = self.module.param_hook(self.cfg, self.mcfg, job)
            params.update({k.upper(): v for k, v in (injected or {}).items()})

        if mode == "modify":
            # Copy source to an output copy and modify it in place
            target = backup.mirror_to_output(job.source, job.rel, self.cfg.output_path)
            if self.cfg.overwrite_source:
                target = job.source  # explicitly allow modifying the source file
            params["TARGET"] = str(target).replace("\\", "/")
            params["SAVE"] = True
        elif mode == "convert":
            target = job.source
            params["TARGET"] = str(target).replace("\\", "/")
            params["SAVE"] = False  # written to OUTPUT explicitly via SAVEAS
        else:  # readonly
            target = job.source
            params["TARGET"] = str(target).replace("\\", "/")
            params["SAVE"] = False

        return target, params

    def _run_one(self, job: discovery.Job) -> FileOutcome:
        start = time.perf_counter()
        try:
            if self.cfg.backup_enabled:
                backup.backup_source(job.source, job.rel, self.cfg.backup_path)

            target, params = self._prepare(job)

            safe_name = job.key.replace("/", "__")
            scr_path = self.run_dir / f"{safe_name}.scr"
            lisp_log = self.lisp_log_dir / f"{safe_name}.log"

            scriptgen.build_run_script(
                scr_path=scr_path,
                common_lsp=self.common_lsp,
                module_lsps=self.module_lsps,
                entry=self.module.entry,
                params=params,
                lisp_log=lisp_log,
                encoding=self.cfg.script_encoding,
            )

            result = accore.run(
                exe=self.exe,
                drawing=target,
                script=scr_path,
                timeout=self.cfg.timeout_seconds,
                product=self.cfg.product,
                language=self.cfg.language,
            )
            elapsed = time.perf_counter() - start

            if result.timed_out:
                return FileOutcome(
                    job.key,
                    "failed",
                    f"Timed out (> {self.cfg.timeout_seconds}s)",
                    elapsed,
                )

            status, reason = parse_acb_status(
                result.stdout,
                result.stderr,
                returncode=result.returncode,
                timed_out=False,
            )
            if status == "ok":
                return FileOutcome(job.key, "ok", "", elapsed, output=params.get("OUTPUT", ""))
            return FileOutcome(job.key, "failed", reason, elapsed)
        except Exception as e:  # noqa: BLE001 isolate per-file errors, do not abort the whole run
            elapsed = time.perf_counter() - start
            return FileOutcome(job.key, "failed", f"Orchestration error: {e}", elapsed)

    # ------------------------------------------------------------------
    def run(self, dry_run: bool = False) -> None:
        exts = None
        if self.module.id == "m02":
            # Version conversion also accepts dwg / dxf as source
            exts = {".dwg", ".dxf"}
        jobs = discovery.discover(self.cfg.input_path, self.cfg.recursive, exts)
        self.reporter.info(f"Module {self.module.id} {self.module.name}")
        self.reporter.info(f"accoreconsole: {self.exe}")
        self.reporter.info(f"Input directory: {self.cfg.input_path}  found {len(jobs)} drawing(s)")

        pending: list[discovery.Job] = []
        for job in jobs:
            if self.cfg.resume and self.state.is_done(job.key, job.source):
                self.reporter.record(FileOutcome(job.key, "skipped", "resume: already processed"))
            else:
                pending.append(job)

        if dry_run:
            for job in pending:
                self.reporter.info(f"[dry-run] pending: {job.key}")
            self.reporter.finalize()
            return

        def _cancelled() -> bool:
            return self.cancel_event is not None and self.cancel_event.is_set()

        workers = max(1, self.cfg.max_workers)
        if workers == 1:
            for job in pending:
                if _cancelled():
                    self.reporter.warning("Stop requested; aborting further processing")
                    break
                outcome = self._run_one(job)
                self.reporter.record(outcome)
                if outcome.status == "ok":
                    self.state.mark_done(job.key, job.source)
                    self.state.save()
        else:
            with ThreadPoolExecutor(max_workers=workers) as pool:
                futs = {pool.submit(self._run_one, job): job for job in pending}
                for fut in as_completed(futs):
                    job = futs[fut]
                    outcome = fut.result()
                    self.reporter.record(outcome)
                    if outcome.status == "ok":
                        self.state.mark_done(job.key, job.source)
                    if _cancelled():
                        for f in futs:
                            f.cancel()
            self.state.save()

        # Module post-processing (e.g. Excel aggregation)
        if self.module.finalize:
            try:
                self.module.finalize(self.cfg, jobs, self.cfg.log_path)
                self.reporter.info("Post-processing complete (report generated in output/_reports)")
            except Exception as e:  # noqa: BLE001
                self.reporter.error(f"Post-processing failed: {e}")

        self.reporter.finalize()
