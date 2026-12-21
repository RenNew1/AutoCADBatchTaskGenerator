"""Parse ACB-STATUS markers from accoreconsole combined output."""

from __future__ import annotations

import re

_STATUS_OK = re.compile(r"ACB-STATUS\s+OK")
_STATUS_FAIL = re.compile(r"ACB-STATUS\s+FAIL\s*(.*)")


def parse_acb_status(
    stdout: str,
    stderr: str = "",
    *,
    returncode: int = 0,
    timed_out: bool = False,
) -> tuple[str, str]:
    """Return ``(status, message)`` where *status* is ``ok`` or ``failed``."""
    if timed_out:
        return "failed", "Timed out"
    text = stdout + "\n" + stderr
    fail = _STATUS_FAIL.search(text)
    if fail:
        reason = fail.group(1).strip() or "LISP reported failure"
        return "failed", reason
    if _STATUS_OK.search(text):
        return "ok", ""
    return (
        "failed",
        f"No status marker returned (exit code {returncode}); likely corrupt or crashed",
    )
