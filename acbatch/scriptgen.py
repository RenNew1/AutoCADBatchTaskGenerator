"""Run-script generation: serialize Python-side parameters into AutoLISP and assemble a per-file .scr.

Unified script-loading rules (doc 4.2):
  1. First set global environment variables (log path, input/output paths, param table).
  2. Load the shared LISP library acb-common.lsp.
  3. Load the module's LISP libraries.
  4. Call the module's entry function (the entry handles silent error handling and save/exit).

Parameters are passed as the quoted association list *acb-params*, read on the LISP side with (acb:param 'KEY def).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any


def _p(path: Path | str) -> str:
    """Convert a path to a LISP-friendly form: forward slashes."""
    return str(path).replace("\\", "/")


def _esc(s: str) -> str:
    return s.replace("\\", "\\\\").replace('"', '\\"')


def datum(v: Any) -> str:
    """Serialize a Python value into an AutoLISP data literal (for a quoted context)."""
    if v is None:
        return "nil"
    if isinstance(v, bool):
        return "T" if v else "nil"
    if isinstance(v, (int, float)):
        return repr(v)
    if isinstance(v, str):
        return f'"{_esc(v)}"'
    if isinstance(v, (list, tuple)):
        return "(" + " ".join(datum(x) for x in v) + ")"
    if isinstance(v, dict):
        pairs = []
        for k, val in v.items():
            key = str(k).upper()
            pairs.append(f"({key} . {datum(val)})")
        return "(" + " ".join(pairs) + ")"
    # Fallback: treat as a string
    return f'"{_esc(str(v))}"'


def build_run_script(
    scr_path: Path,
    common_lsp: Path,
    module_lsps: list[Path],
    entry: str,
    params: dict[str, Any],
    lisp_log: Path,
    encoding: str = "utf-8",
) -> Path:
    """Write the per-file run script scr_path and return its path."""
    lines: list[str] = []
    # SECURELOAD=0: allow silently loading LISP from this project (an untrusted path);
    # otherwise, with no one to respond, accoreconsole refuses with "File load canceled".
    lines.append('(setvar "SECURELOAD" 0)')
    # Turn off interactive prompts to minimize unexpected blocking during silent runs
    lines.append('(setvar "CMDECHO" 0)')
    lines.append('(setvar "FILEDIA" 0)')
    lines.append('(setvar "CMDDIA" 0)')
    lines.append('(setvar "EXPERT" 5)')
    lines.append(f'(setq *acb-logfile* "{_p(lisp_log)}")')
    lines.append(f'(load "{_p(common_lsp)}")')
    for m in module_lsps:
        lines.append(f'(load "{_p(m)}")')
    lines.append(f"(setq *acb-params* '{datum(params)})")
    lines.append(f"({entry})")

    scr_path.parent.mkdir(parents=True, exist_ok=True)
    scr_path.write_text("\n".join(lines) + "\n", encoding=encoding, errors="replace")
    return scr_path
