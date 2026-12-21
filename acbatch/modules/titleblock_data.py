"""Module 5 parameter injection: match the current drawing's titleblock data row from Excel / CSV.

AutoLISP cannot read Excel directly, so the Python side implements "bulk import/backfill
from Excel": read the data table, match the current drawing by key_column (default: the
filename without extension), merge the global fields + that row's fields into FIELDS, and
inject them into LISP.

Structure of config/field_mapping.json:
{
  "data_source": "config/titleblock_data.xlsx",  // may be .xlsx / .csv; if empty, only global_fields is used
  "key_column": "文件名",                          // column name used to match the drawing
  "match_by": "filename",                          // filename = match key_column by filename
  "block_filter": "*",                             // titleblock block-name wildcard
                                                 // (restrict edits to titleblock blocks)
  "blank_overwrite": false,                         // whether blank values overwrite existing attributes
  "global_fields": {"项目名称": "示例项目", "审核人": "张三"},
  "columns": ["图号", "图名", "版本", "设计人", "日期"]  // attribute-tag columns to backfill
}

FIELDS is passed to LISP as a list of string pairs: ((\"图号\" \"A-01\") (\"图名\" \"总平面\") ...)
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any


def _load_rows(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    if path.suffix.lower() in (".xlsx", ".xlsm"):
        return _load_xlsx(path)
    return _load_csv(path)


def _load_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        return [dict(r) for r in csv.DictReader(fh)]


def _load_xlsx(path: Path) -> list[dict[str, str]]:
    from openpyxl import load_workbook

    wb = load_workbook(path, read_only=True, data_only=True)
    ws = wb.active
    rows_iter = ws.iter_rows(values_only=True)
    try:
        header = [str(c) if c is not None else "" for c in next(rows_iter)]
    except StopIteration:
        return []
    out: list[dict[str, str]] = []
    for row in rows_iter:
        rec = {}
        for i, val in enumerate(row):
            if i < len(header):
                rec[header[i]] = "" if val is None else str(val)
        out.append(rec)
    return out


def hook(cfg, mcfg: dict[str, Any], job) -> dict[str, Any]:
    global_fields: dict[str, str] = dict(mcfg.get("global_fields", {}))
    columns = mcfg.get("columns")
    key_column = mcfg.get("key_column", "文件名")
    block_filter = mcfg.get("block_filter", "*")
    blank_overwrite = bool(mcfg.get("blank_overwrite", False))

    matched: dict[str, str] = {}
    data_source = mcfg.get("data_source")
    if data_source:
        src = Path(data_source)
        if not src.is_absolute():
            from ..paths import get_project_root

            src = get_project_root() / src
        rows = _load_rows(src)
        stem = job.source.stem
        for r in rows:
            if str(r.get(key_column, "")).strip() == stem:
                matched = r
                break

    # Merge: global fields as the base, row fields override
    merged: dict[str, str] = dict(global_fields)
    if matched:
        wanted = columns if columns else [k for k in matched if k != key_column]
        for col in wanted:
            if col in matched:
                merged[col] = matched[col]

    fields = [[k, v] for k, v in merged.items()]
    return {
        "FIELDS": fields,
        "BLOCK_FILTER": block_filter,
        "BLANK_OVERWRITE": blank_overwrite,
    }
