"""Command-line entry point.

Usage examples:
  python -m acbatch list                     # list all modules
  python -m acbatch doctor                   # check the accoreconsole environment
  python -m acbatch run m01                   # run module 1 (batch PDF plotting)
  python -m acbatch run m03 --set backup_enabled=false --set max_workers=4
  python -m acbatch run m02 --set input_dir=D:/dwgs --dry-run
  python -m acbatch reset m01                  # clear module 1's resume records
"""

from __future__ import annotations

import argparse
import sys

from . import accore, modules
from .config import load_config
from .orchestrator import Orchestrator
from .resume import ResumeState


def _parse_sets(pairs: list[str]) -> dict[str, str]:
    out: dict[str, str] = {}
    for p in pairs or []:
        if "=" not in p:
            raise SystemExit(f"--set requires key=value form: {p!r}")
        k, v = p.split("=", 1)
        out[k.strip()] = v.strip()
    return out


def cmd_list(args: argparse.Namespace) -> int:
    print("Available modules:\n")
    for m in modules.list_modules():
        print(f"  {m.id}  {m.name}  [{m.mode}]")
        print(f"        {m.description}")
    return 0


def cmd_doctor(args: argparse.Namespace) -> int:
    cfg = load_config(args.config, _parse_sets(args.set))
    exe = accore.find_accoreconsole(cfg.accoreconsole_path or None)
    print(f"Config file   : {args.config or '(default config/settings.json)'}")
    print(f"Input dir     : {cfg.input_path}  ({'exists' if cfg.input_path.exists() else 'missing'})")
    print(f"Output dir    : {cfg.output_path}")
    print(f"Backup dir    : {cfg.backup_path}  (backup={'on' if cfg.backup_enabled else 'off'})")
    print(f"Log dir       : {cfg.log_path}")
    if exe is None:
        print("accoreconsole : not found! Please set accoreconsole_path in settings.json")
        return 1
    ver = accore.detect_version(exe)
    print(f"accoreconsole : {exe}")
    print(f"Detected ver. : {ver}  (minimum required {cfg.min_acad_version})")
    if ver is not None and ver < cfg.min_acad_version:
        print("Warning       : version below the minimum; the run will be refused")
        return 1
    print("Environment check passed.")
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    cfg = load_config(args.config, _parse_sets(args.set))
    module = modules.get(args.module)
    orch = Orchestrator(cfg, module)
    orch.run(dry_run=args.dry_run)
    r = orch.reporter.report
    return 0 if r.failed_count == 0 else 2


def cmd_gui(args: argparse.Namespace) -> int:
    from . import gui

    gui.main()
    return 0


def cmd_reset(args: argparse.Namespace) -> int:
    cfg = load_config(args.config, _parse_sets(args.set))
    st = ResumeState(cfg.log_path, args.module)
    st.clear()
    print(f"Cleared module {args.module}'s resume records.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="acbatch",
        description="AutoCAD Batch Task Generator (AccoreConsole + AutoLISP + SCR)",
    )
    p.add_argument("-c", "--config", default=None, help="path to settings.json")
    p.add_argument(
        "--set",
        action="append",
        default=[],
        metavar="key=value",
        help="override a config item; may be given multiple times",
    )

    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="list all modules").set_defaults(func=cmd_list)
    sub.add_parser("doctor", help="check the accoreconsole environment and directories").set_defaults(func=cmd_doctor)
    sub.add_parser("gui", help="launch the graphical interface").set_defaults(func=cmd_gui)

    pr = sub.add_parser("run", help="run the specified module")
    pr.add_argument("module", help="module id, e.g. m01")
    pr.add_argument("--dry-run", action="store_true", help="only list pending files, do not actually run")
    pr.set_defaults(func=cmd_run)

    prs = sub.add_parser("reset", help="clear the specified module's resume records")
    prs.add_argument("module")
    prs.set_defaults(func=cmd_reset)

    return p


def _force_utf8_io() -> None:
    """The Windows console defaults to cp1252/GBK and cannot print non-ASCII text; switch to UTF-8."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure:
            try:
                reconfigure(encoding="utf-8")
            except (ValueError, OSError):
                pass


def main(argv: list[str] | None = None) -> int:
    _force_utf8_io()
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
