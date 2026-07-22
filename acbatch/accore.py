"""Locate, version-check and wrap invocation of accoreconsole.exe.

Unified run rules (doc 4.2):
  - Always headless, running silently in the background; never pop up a CAD window.
  - Optimized loading: load custom LISP libraries first, then execute the SCR commands.
  - A single-file error does not abort the whole task; the caller catches timeouts /
    non-zero exits and records them.
"""
from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from pathlib import Path


# Probe patterns for common accoreconsole.exe install locations (Windows)
_PROBE_GLOBS = [
    r"C:/Program Files/Autodesk/AutoCAD */accoreconsole.exe",
    r"C:/Program Files/Autodesk/AutoCAD * */accoreconsole.exe",
    r"C:/Program Files/Autodesk/*/accoreconsole.exe",
]


@dataclass
class RunResult:
    returncode: int
    stdout: str
    stderr: str
    timed_out: bool = False

    @property
    def ok(self) -> bool:
        return self.returncode == 0 and not self.timed_out


def _decode(raw: bytes) -> str:
    """accoreconsole outputs UTF-16LE on Windows; fall back to UTF-8/GBK for compatibility."""
    if not raw:
        return ""
    # UTF-16LE signature: ASCII bytes followed by many 0x00 bytes
    if raw[:200].count(0) > 10:
        try:
            return raw.decode("utf-16-le", errors="replace")
        except Exception:  # noqa: BLE001
            pass
    for enc in ("utf-8", "mbcs"):
        try:
            return raw.decode(enc, errors="replace")
        except (LookupError, UnicodeDecodeError):
            continue
    return raw.decode("latin-1", errors="replace")


def find_accoreconsole(explicit: str | None = None) -> Path | None:
    """Locate accoreconsole.exe.

    If explicit is non-empty, use it directly; otherwise probe common install
    paths and pick the highest version.
    """
    if explicit:
        p = Path(explicit)
        return p if p.exists() else None

    import glob as _glob

    candidates: list[Path] = []
    for pattern in _PROBE_GLOBS:
        candidates.extend(Path(x) for x in _glob.glob(pattern))

    candidates = [c for c in candidates if c.exists()]
    if not candidates:
        return None

    # Pick the one with the largest year in its path (AutoCAD 2024 > 2020 ...)
    def year_key(p: Path) -> int:
        m = re.search(r"(20\d{2})", str(p))
        return int(m.group(1)) if m else 0

    candidates.sort(key=year_key, reverse=True)
    return candidates[0]


def detect_version(exe: Path) -> int | None:
    """Infer the AutoCAD version year from the executable path (for min-version checks)."""
    m = re.search(r"(20\d{2})", str(exe))
    return int(m.group(1)) if m else None


def run(
    exe: Path,
    drawing: Path,
    script: Path,
    timeout: int,
    product: str = "",
    language: str = "",
) -> RunResult:
    """Execute script against a single drawing.

    accoreconsole command line (as specified in the docs):
        accoreconsole.exe /i <drawing.dwg> /s <script.scr>
    The script then (load ...)s the custom LISP libraries internally.
    """
    cmd: list[str] = [str(exe), "/i", str(drawing), "/s", str(script)]
    if product:
        cmd += ["/product", product]
    if language:
        cmd += ["/l", language]

    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,        # Capture raw bytes, decode manually (accoreconsole is UTF-16LE)
            stdin=subprocess.DEVNULL,   # Key: feed EOF to any trailing interactive prompt to avoid hangs
            timeout=timeout,
            # Silent, background: do not create a new console window
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return RunResult(proc.returncode, _decode(proc.stdout), _decode(proc.stderr))
    except subprocess.TimeoutExpired as e:
        return RunResult(-1, _decode(e.stdout or b""), _decode(e.stderr or b""), timed_out=True)
