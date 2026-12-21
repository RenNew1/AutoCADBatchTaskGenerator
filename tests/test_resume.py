"""Tests for resume checkpoint state."""

from __future__ import annotations

from pathlib import Path

from acbatch.resume import ResumeState


def test_resume_fingerprint_and_mark(tmp_path: Path) -> None:
    dwg = tmp_path / "a.dwg"
    dwg.write_bytes(b"x" * 10)
    state = ResumeState(tmp_path / "log", "m99")
    key = "a.dwg"
    assert not state.is_done(key, dwg)
    state.mark_done(key, dwg)
    assert state.is_done(key, dwg)
    state.save()
    state2 = ResumeState(tmp_path / "log", "m99")
    assert state2.is_done(key, dwg)


def test_resume_clear(tmp_path: Path) -> None:
    dwg = tmp_path / "b.dwg"
    dwg.write_text("1", encoding="utf-8")
    state = ResumeState(tmp_path / "log", "m99")
    state.mark_done("b.dwg", dwg)
    state.save()
    state.clear()
    assert not state.is_done("b.dwg", dwg)
