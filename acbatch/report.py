"""Unified logging and report output (doc 4.2 log output spec).

Each run produces a timestamped log summarizing: success count / failure count /
skip count / list of failed files / elapsed time. Failures are also written to a
separate error report for traceability.
"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path


def _now_tag() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def _ts() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


@dataclass
class FileOutcome:
    key: str
    status: str            # ok / failed / skipped
    reason: str = ""
    elapsed: float = 0.0
    output: str = ""


@dataclass
class RunReport:
    module: str
    started: str = field(default_factory=_ts)
    outcomes: list[FileOutcome] = field(default_factory=list)

    def add(self, outcome: FileOutcome) -> None:
        self.outcomes.append(outcome)

    @property
    def ok_count(self) -> int:
        return sum(1 for o in self.outcomes if o.status == "ok")

    @property
    def failed_count(self) -> int:
        return sum(1 for o in self.outcomes if o.status == "failed")

    @property
    def skipped_count(self) -> int:
        return sum(1 for o in self.outcomes if o.status == "skipped")

    @property
    def total_elapsed(self) -> float:
        return sum(o.elapsed for o in self.outcomes)


class Reporter:
    """Wraps logging to console + log file, and produces JSON/text reports."""

    def __init__(self, log_dir: Path, module: str,
                 extra_handlers: list[logging.Handler] | None = None):
        self.log_dir = log_dir
        self.module = module
        self.tag = _now_tag()
        log_dir.mkdir(parents=True, exist_ok=True)

        self.log_file = log_dir / f"{module}_{self.tag}.log"
        self.report_json = log_dir / f"{module}_{self.tag}.report.json"
        self.error_file = log_dir / f"{module}_{self.tag}.errors.log"

        self.logger = logging.getLogger(f"acbatch.{module}.{self.tag}")
        self.logger.setLevel(logging.INFO)
        self.logger.handlers.clear()
        self.logger.propagate = False

        fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s",
                                datefmt="%Y-%m-%d %H:%M:%S")
        fh = logging.FileHandler(self.log_file, encoding="utf-8")
        fh.setFormatter(fmt)
        self.logger.addHandler(fh)

        # Console handler: under a GUI (pythonw) sys.stderr may be None, so skip it to avoid errors
        import sys as _sys
        if _sys.stderr is not None:
            ch = logging.StreamHandler()
            ch.setFormatter(fmt)
            self.logger.addHandler(ch)

        # Extra handlers (e.g. the GUI's queue handler) for real-time streaming of logs
        for h in (extra_handlers or []):
            if h.formatter is None:
                h.setFormatter(fmt)
            self.logger.addHandler(h)

        self.report = RunReport(module=module)

    def info(self, msg: str) -> None:
        self.logger.info(msg)

    def warning(self, msg: str) -> None:
        self.logger.warning(msg)

    def error(self, msg: str) -> None:
        self.logger.error(msg)

    def record(self, outcome: FileOutcome) -> None:
        self.report.add(outcome)
        if outcome.status == "ok":
            self.logger.info("OK    %s (%.1fs)", outcome.key, outcome.elapsed)
        elif outcome.status == "skipped":
            self.logger.info("SKIP  %s (%s)", outcome.key, outcome.reason)
        else:
            self.logger.error("FAIL  %s :: %s", outcome.key, outcome.reason)

    def finalize(self) -> RunReport:
        r = self.report
        summary = (
            f"Done: {r.ok_count} succeeded / {r.failed_count} failed / "
            f"{r.skipped_count} skipped / total elapsed {r.total_elapsed:.1f}s"
        )
        self.logger.info(summary)

        # JSON report
        payload = {
            "module": r.module,
            "started": r.started,
            "finished": _ts(),
            "ok": r.ok_count,
            "failed": r.failed_count,
            "skipped": r.skipped_count,
            "total_elapsed_sec": round(r.total_elapsed, 2),
            "files": [
                {
                    "key": o.key,
                    "status": o.status,
                    "reason": o.reason,
                    "elapsed_sec": round(o.elapsed, 2),
                    "output": o.output,
                }
                for o in r.outcomes
            ],
        }
        self.report_json.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )

        # List of failures
        failures = [o for o in r.outcomes if o.status == "failed"]
        if failures:
            lines = [f"# {r.module} list of failed files  generated at {_ts()}", ""]
            lines += [f"{o.key}\t{o.reason}" for o in failures]
            self.error_file.write_text("\n".join(lines), encoding="utf-8")

        for h in list(self.logger.handlers):
            h.close()
            self.logger.removeHandler(h)
        return r
