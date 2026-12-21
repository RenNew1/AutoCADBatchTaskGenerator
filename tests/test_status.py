"""Tests for accoreconsole status marker parsing."""

from __future__ import annotations

from acbatch.status import parse_acb_status


def test_ok_marker() -> None:
    assert parse_acb_status("noise\nACB-STATUS OK\n") == ("ok", "")


def test_fail_marker_with_reason() -> None:
    status, msg = parse_acb_status("ACB-STATUS FAIL empty PDF")
    assert status == "failed"
    assert msg == "empty PDF"


def test_fail_marker_empty_reason() -> None:
    status, msg = parse_acb_status("ACB-STATUS FAIL\n")
    assert status == "failed"
    assert msg == "LISP reported failure"


def test_no_marker() -> None:
    status, msg = parse_acb_status("crash", returncode=1)
    assert status == "failed"
    assert "No status marker" in msg


def test_timed_out() -> None:
    status, msg = parse_acb_status("", timed_out=True)
    assert status == "failed"
    assert msg == "Timed out"


def test_utf16_style_output_in_utf8_string() -> None:
    blob = "Log line\nACB-STATUS OK\r\n"
    assert parse_acb_status(blob) == ("ok", "")
