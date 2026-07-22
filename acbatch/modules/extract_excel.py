"""Module 8 post-processing: aggregate the per-drawing exported data files into an Excel report.

The LISP side (m08-data-extract.lsp) writes one `<drawing>.acbdata` file per drawing
into the output directory, containing tab-separated records:
    a leading `#META` line gives drawing-level info (drawing number/name/layout count/entity count...),
    the remaining lines are individual detail rows (e.g. block attributes / materials).
This module reads all .acbdata files and generates:
    - a drawing index (one summary row per drawing)
    - a detail list (all details merged)
If openpyxl is not installed, it falls back to CSV output.
"""
from __future__ import annotations

import csv
from pathlib import Path


DATA_EXT = ".acbdata"


def _read_data_file(path: Path) -> tuple[dict, list[dict]]:
    """Parse a single .acbdata. Return (drawing-level meta, list of detail rows)."""
    meta: dict[str, str] = {"文件": path.stem}
    rows: list[dict] = []
    headers: list[str] = []
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not raw.strip():
            continue
        parts = raw.split("\t")
        tag = parts[0]
        if tag == "#META":
            # #META  key=value  key=value ...
            for kv in parts[1:]:
                if "=" in kv:
                    k, v = kv.split("=", 1)
                    meta[k] = v
        elif tag == "#HEAD":
            headers = parts[1:]
        elif tag == "#ROW":
            values = parts[1:]
            row = {"文件": path.stem}
            for i, val in enumerate(values):
                col = headers[i] if i < len(headers) else f"col{i}"
                row[col] = val
            rows.append(row)
    return meta, rows


def finalize(cfg, jobs, log_dir: Path) -> None:
    """Scan all .acbdata files under output and export an aggregated report to output/_reports/."""
    output_dir = cfg.output_path
    data_files = sorted(output_dir.rglob(f"*{DATA_EXT}"))
    if not data_files:
        return

    catalog: list[dict] = []
    details: list[dict] = []
    for f in data_files:
        meta, rows = _read_data_file(f)
        catalog.append(meta)
        details.extend(rows)

    report_dir = output_dir / "_reports"
    report_dir.mkdir(parents=True, exist_ok=True)

    try:
        _write_xlsx(report_dir / "图纸数据汇总.xlsx", catalog, details)
    except ImportError:
        _write_csv(report_dir / "图纸目录.csv", catalog)
        _write_csv(report_dir / "明细清单.csv", details)


def _all_keys(rows: list[dict]) -> list[str]:
    keys: list[str] = []
    for r in rows:
        for k in r:
            if k not in keys:
                keys.append(k)
    return keys


def _write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        return
    keys = _all_keys(rows)
    with path.open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in keys})


def _write_xlsx(path: Path, catalog: list[dict], details: list[dict]) -> None:
    from openpyxl import Workbook  # lazy import; if not installed, triggers the fallback

    wb = Workbook()
    ws1 = wb.active
    ws1.title = "图纸目录"
    _fill_sheet(ws1, catalog)

    ws2 = wb.create_sheet("明细清单")
    _fill_sheet(ws2, details)

    wb.save(path)


def _fill_sheet(ws, rows: list[dict]) -> None:
    if not rows:
        ws.append(["(无数据)"])
        return
    keys = _all_keys(rows)
    ws.append(keys)
    for r in rows:
        ws.append([r.get(k, "") for k in keys])
