# Help — AutoCAD Batch Task Generator

More documentation (architecture, troubleshooting, config): [docs/README.md](docs/README.md).

A headless AutoCAD batch processor built on **accoreconsole + AutoLISP + SCR**.
It runs silently in the background (no CAD window), processes every DWG in a
folder, and never touches your originals unless you explicitly ask it to.

---

## 1. Requirements

- **AutoCAD 2014 or newer** (must include `accoreconsole.exe`).
- **Python 3.9+**.
- Optional: `pip install -r requirements.txt` — only needed to export Excel
  (module 8) or read an Excel data source (module 5). Without it, module 8
  falls back to CSV.

## 2. Start the graphical interface

- Double-click **`启动界面.pyw`**, or
- Run: `python -m acbatch gui`

The window language defaults to **English** and can be switched to
**中文 / 日本語 / 한국어** with the *Language* selector (top-right). Your choice,
folders and options are remembered between sessions.

## 3. Run a job (GUI)

1. **Module** – choose one of the 10 functions (see §6).
2. **Input folder** – *Browse…* to the folder of drawings to process
   (chosen fresh each run — nothing is hard-coded).
3. **Output folder** – where results (modified DWG / PDF / Excel) are written,
   mirroring the input folder structure.
4. **Backup folder** – originals are copied here before processing.
5. **accoreconsole.exe** – leave blank to auto-detect the newest AutoCAD, or
   *Browse…* to a specific one.
6. Set options, then click **Run**. Progress streams into the log box.

### Buttons
| Button | Action |
|--------|--------|
| Check env | Verify accoreconsole is found and the folders exist. |
| Clear resume state | Forget which files were done, so the next run redoes all. |
| Edit module config | Open `config/<module>.json` to change detailed parameters. |
| Open output folder | Open the results folder in Explorer. |
| Stop | Abort after the current file finishes. |
| Help | Show a short in-app quick guide. |

### Options
- **Back up originals** – copy each source to the backup folder first.
- **Recurse subfolders** – include all nested folders.
- **Resume** – skip files already processed successfully (by path + timestamp).
- **Overwrite source** – *danger*: edit the source files in place instead of a copy.
- **Dry run** – list what would be processed without executing.
- **Workers** – number of parallel accoreconsole processes.
- **Timeout per file** – a file exceeding this is marked failed and skipped.

## 4. Command line (optional)

```
python -m acbatch list                 # list all modules
python -m acbatch doctor               # check environment
python -m acbatch gui                  # launch the GUI
python -m acbatch run m03              # run a module
python -m acbatch run m03 --dry-run
python -m acbatch run m02 --set input_dir=D:/dwgs --set max_workers=4
python -m acbatch reset m03            # clear resume state for a module
```

`--set key=value` overrides any setting from `config/settings.json`.

## 5. Where things go

| Folder | Contents |
|--------|----------|
| input   | Drawings to process (or point elsewhere in the GUI). |
| output  | Results: processed DWG / PDF / Excel, plus `_reports/`. |
| backup  | Copies of the original files. |
| log     | Timestamped run logs, JSON reports, error lists, resume state. |
| config  | Per-module parameter files (`*.json`). |
| script  | AutoLISP function modules. |
| scr     | Base SCR command templates. |

## 6. The 10 modules

| id | Function | Mode |
|----|----------|------|
| m01 | Batch print / export PDF | read-only |
| m02 | Batch DWG version convert (incl. DXF) | convert |
| m03 | Batch repair (AUDIT) & purge | modify |
| m04 | Layer standardization | modify |
| m05 | Title block attribute edit (Excel-driven) | modify |
| m06 | Text find & replace | modify |
| m07 | External reference (Xref) handling | modify |
| m08 | Extract drawing data to Excel | read-only |
| m09 | Layout & style cleanup | modify |
| m10 | Compliance check + pipeline | modify |

**Modes:** *read-only* exports only (never saves the drawing); *modify* edits a
copy in the output folder and saves it; *convert* saves-as into the output
folder. The source is never changed unless **Overwrite source** is on.

## 7. Module parameters

Business parameters (plot style, layer mapping, replacement rules, extraction
fields, pipeline steps, …) live in `config/<module>.json`. Open them from the
GUI with **Edit module config**, or edit the files directly.

Module 5 (title block) can pull values from an Excel/CSV: set `data_source` and
`key_column` in `config/field_mapping.json`; rows are matched to drawings by
file name and filled into the matching title-block attributes.

## 8. Notes

- accoreconsole outputs UTF-16 and blocks loading from untrusted paths; the
  tool handles both automatically.
- The `-PLOT` (m01) and `SAVEAS` (m02) prompt order can vary by AutoCAD version.
  m01 is calibrated for AutoCAD 2027; if another version errors, check
  `log/lisp/m01/` for the command echo and adjust the sequence in
  `script/m01-plot-pdf.lsp`.
- On non-Chinese Windows, Chinese text written to log/data files may appear as
  `\U+XXXX` escapes; on a Chinese (GBK) system it is written natively. This does
  not affect functionality.
- Before a large batch, use **Dry run** and validate on a few sample drawings.
