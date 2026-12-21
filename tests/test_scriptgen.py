"""Unit tests for LISP parameter serialization and SCR generation."""

from __future__ import annotations

from pathlib import Path

from acbatch.scriptgen import build_run_script, datum


def test_datum_primitives() -> None:
    assert datum(None) == "nil"
    assert datum(True) == "T"
    assert datum(False) == "nil"
    assert datum(42) == "42"
    assert datum('a"b\\c') == '"a\\"b\\\\c"'


def test_datum_dict_uppercases_keys() -> None:
    s = datum({"module": "m01", "nested": {"tag": "图号"}})
    assert "MODULE" in s
    assert "NESTED" in s


def test_build_run_script_includes_secureload_and_params(tmp_path: Path) -> None:
    scr = tmp_path / "run.scr"
    common = tmp_path / "acb-common.lsp"
    mod = tmp_path / "m01.lsp"
    common.write_text(";", encoding="utf-8")
    mod.write_text(";", encoding="utf-8")
    log = tmp_path / "out.log"
    build_run_script(
        scr_path=scr,
        common_lsp=common,
        module_lsps=[mod],
        entry="acb:m01-run",
        params={"SOURCE": "C:/in/a.dwg", "SAVE": False},
        lisp_log=log,
    )
    text = scr.read_text(encoding="utf-8")
    assert 'SECURELOAD" 0)' in text
    assert "*acb-params*" in text
    assert "(acb:m01-run)" in text
    assert str(log).replace("\\", "/") in text
