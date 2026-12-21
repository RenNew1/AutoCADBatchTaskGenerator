"""Tests for accoreconsole output decoding."""

from __future__ import annotations

from acbatch.accore import _decode


def test_decode_utf16_le_ascii() -> None:
    raw = "ACB-STATUS OK".encode("utf-16-le")
    out = _decode(raw)
    assert "ACB-STATUS OK" in out


def test_decode_empty() -> None:
    assert _decode(b"") == ""
