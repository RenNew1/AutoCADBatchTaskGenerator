# AutoCAD Batch Task Generator — Development Specification

**Audience:** AI coding tools and developers who will rebuild, reimplement, or
extend this system. This document is self-contained: it consolidates the
original requirements and every subsequent change request into one buildable
spec, and records runtime constraints that were verified on real AutoCAD.

**Status:** Implemented and verified on **AutoCAD 2027 accoreconsole**
(modules m01/m03/m04/m08/m10 run end-to-end; the rest reuse the same verified
infrastructure). Codebase and GUI default are **English**; GUI is localized to
English / 中文 / 日本語 / 한국어.

---

## 1. Purpose & goals

A headless, unattended **AutoCAD batch processor** for engineering/architecture
drawing workflows (production, standardization, archiving, delivery). It
processes every DWG in a folder tree silently in the background — no CAD window
— and never modifies originals unless explicitly told to.

Design goals (hard requirements):

1. Run silently in a headless console; never pop up a CAD window.
2. A single-file error/timeout/corruption must not abort the whole batch.
3. Complete, traceable per-run logs (success/fail/skip counts, failed-file list,
   elapsed time).
4. Zero data loss on originals; automatic backup.
5. Resume support (skip already-done files), concurrency, custom parameters.
6. Modules are decoupled: each can run standalone or chained in a pipeline.

## 2. Fixed technical decisions (do not change)

- **Execution engine:** every feature is built on **accoreconsole.exe +
  AutoLISP**, with **SCR** only as a thin bootstrap layer. All batch tasks run
  headless. No GUI CAD automation, no COM/ActiveX (see §6 — COM is unavailable).
- **Orchestrator language:** **Python 3.9+** (stdlib only for core; `openpyxl`
  optional for Excel). It walks files, generates a per-file `.scr`, invokes
  accoreconsole once per drawing, parses status, logs, resumes, and reports.
- **Version floor:** AutoCAD **2014+**. Lower versions are rejected up front.
- **GUI:** Python **tkinter** (stdlib, no third-party dep).

## 3. Business requirements (condensed TOP-10 → 10 modules)

The original spec listed 10 customer business needs; they map 1:1 to 10
functional modules:

| id  | Module | Mode | Core behavior |
|-----|--------|------|---------------|
| m01 | Batch print / export PDF | read-only | Iterate paper-space layouts, apply CTB/STB, mono/color, name PDFs by title-block field, export silently, mirror directory tree. |
| m02 | DWG version convert | convert | Save-as to 2000–2018 or DWG↔DXF, auto-backup, skip corrupt files. |
| m03 | Repair & purge | modify | AUDIT + full PURGE (redundant styles, empty layers, invalid entities), optional Xref bind, shrink file size. |
| m04 | Layer standardization | modify | Map layer name/color/lineweight/linetype by wildcard, freeze/lock/off, purge empty layers, keep all layer geometry. |
| m05 | Title block attribute edit | modify | Backfill title-block block attributes (project/drawing no/rev/designer/reviewer/date…), Excel/CSV driven, precise tag matching. |
| m06 | Text find & replace | modify | TEXT/MTEXT/ATTRIB, substring/exact/wildcard match, unify style/height/color. |
| m07 | External reference (Xref) | modify | Reload/refresh/repath/bind/detach/unload, fix broken links. |
| m08 | Data extraction | read-only | Extract title-block attrs + entity counts + detail schedules → per-drawing data file → aggregated Excel/CSV. Read-only. |
| m09 | Layout & style cleanup | modify | Delete redundant/empty layouts, purge dim/linetype/plot styles, unify system vars (LTSCALE/PSLTSCALE/MSLTSCALE). |
| m10 | Compliance + pipeline | modify | Toggleable pipeline: cleanup→repair→layer→text→compliance-check→export; produce a compliance report. |

**Run modes** (the orchestrator decides which file accoreconsole opens and
whether to save):

- `read-only` — open the **source**, export artifacts (PDF/data) to `output/`,
  never save the drawing.
- `modify` — copy source → `output/` mirror, open the **copy**, edit in place,
  `QSAVE`. Source untouched (unless `overwrite_source` is on).
- `convert` — open the **source**, `SAVEAS` into `output/`. Source untouched.

## 4. Project structure (mandatory layout)

```
AutoCADBatchTaskGenerator/
├── acbatch/                     # Python orchestrator package
│   ├── __main__.py              # `python -m acbatch`
│   ├── cli.py                   # subcommands: list / doctor / gui / run / reset
│   ├── gui.py                   # tkinter GUI (i18n en/zh/ja/ko)
│   ├── config.py                # defaults + settings.json + --set overrides
│   ├── accore.py                # locate/version-check/invoke accoreconsole; decode UTF-16LE
│   ├── discovery.py             # recursive DWG/DXF file walk
│   ├── backup.py                # backup source + mirror to output
│   ├── resume.py                # per-module resume state (log/.state/<id>.json)
│   ├── report.py                # logging + JSON report + error list
│   ├── scriptgen.py             # serialize params → AutoLISP; build per-file .scr
│   ├── orchestrator.py          # the run loop (prepare→scr→run→parse→record)
│   └── modules/
│       ├── __init__.py          # MODULES registry (Module dataclass)
│       ├── extract_excel.py     # m08 post-processing → Excel/CSV
│       └── titleblock_data.py   # m05 Excel/CSV row matching (param hook)
├── script/                      # AutoLISP: acb-common.lsp + m01..m10 .lsp
├── scr/                         # base SCR templates (reference; runtime scr is generated)
├── config/                      # settings.json + per-module <name>.json
├── log/                         # run logs, JSON reports, error lists, .state, .run, lisp
├── output/                      # results: DWG / PDF / Excel / _reports
├── backup/                      # original-file backups (mirrored tree)
├── input/                       # default drawings folder (overridable)
├── 启动界面.pyw                  # double-click GUI launcher (pythonw)
├── HELP.md / README.md / requirements.txt
```

Rules: modules decoupled; config separate from code; logs independent; a module
runs standalone or in a pipeline.

## 5. Orchestrator behavior (authoritative)

Per drawing:

1. **Resume check** — skip if `resume` and fingerprint `(mtime:size)` matches the
   recorded done-state for this module.
2. **Backup** — if `backup_enabled`, copy source → `backup/<rel>`.
3. **Prepare target** by mode (see §3); compute `output/<rel>` (with suffix
   change for `.pdf`/`.dxf` where applicable).
4. **Assemble params** (dict) — base keys + module config JSON + optional
   `param_hook` injection (m05).
5. **Generate per-file `.scr`** (see §7) into `log/.run/<id>/`.
6. **Invoke** `accoreconsole.exe /i <target> /s <scr>` with
   `stdin=DEVNULL`, capture bytes, timeout = `timeout_seconds`.
7. **Parse status** from decoded stdout/stderr via `acbatch.status.parse_acb_status`:
   - `ACB-STATUS OK` → success.
   - `ACB-STATUS FAIL <reason>` → failure with reason.
   - timeout → failure "Timed out".
   - neither marker → failure "No status marker … likely corrupt or crashed".
8. **Record** outcome; on success mark resume-done.

Concurrency: `max_workers` threads, each spawning one accoreconsole process.
Cancellation: an optional `cancel_event` (threading.Event) is checked between
files (used by the GUI Stop button). Module `finalize` post-processing runs
after the batch (m08 aggregates Excel/CSV).

Reports (in `log/`): `<id>_<ts>.log`, `<id>_<ts>.report.json`
(ok/failed/skipped/elapsed + per-file), `<id>_<ts>.errors.log` (failures only).

## 6. accoreconsole runtime constraints (VERIFIED — critical)

These were discovered by running against real AutoCAD 2027. Any reimplementation
**must** honor them or it will silently fail:

1. **No COM/ActiveX.** `(vlax-get-acad-object)` returns `nil`. Do **not** use any
   `vla-*` / `vlax-*` object API. Use pure DXF entity access:
   `entget`/`entmod`/`entnext`, `tblnext`, `namedobjdict`/`dictsearch`,
   `ssget "_X"`.
2. **No `(layoutlist)`.** Enumerate layouts via the `ACAD_LAYOUT` dictionary:
   `(dictsearch (namedobjdict) "ACAD_LAYOUT")`, collect group-code `3` entries,
   exclude `"Model"`.
3. **SECURELOAD blocks `(load)` from untrusted paths** (headless = auto-cancel →
   "File load canceled"). The generated `.scr` must set `(setvar "SECURELOAD" 0)`
   before any `(load ...)`.
4. **Output is UTF-16LE.** The Python side must capture raw bytes and decode as
   UTF-16LE (fallback UTF-8/mbcs). The `ACB-STATUS` markers arrive in this
   stream — a UTF-8 decode makes them unmatchable.
5. **`apply` on an anonymous lambda fails** ("bad function"). Do not pass lambdas
   as callables. Provide a selection-set→list helper and iterate with `foreach`.
6. **Trailing prompt hangs.** Run the subprocess with `stdin=DEVNULL` so any
   leftover interactive prompt gets EOF and the process exits.
7. **`-PLOT` / `SAVEAS` prompt order is version-specific.** The m01 `-PLOT`
   answer sequence is calibrated for AutoCAD 2027 (see §9.1). On other versions,
   read the command echo in `log/lisp/m01/` and adjust.
8. **Text-file output uses the OS code page.** On non-Chinese Windows, LISP
   `write-line` emits non-ASCII as `\U+XXXX` escapes; on Chinese (GBK) Windows
   it writes natively. Functionality is unaffected. `script_encoding` (default
   `utf-8`, switchable to `mbcs`) controls the generated `.scr` encoding.

## 7. Python ↔ LISP parameter passing

The generated per-file `.scr` structure (encoding = `script_encoding`):

```lisp
(setvar "SECURELOAD" 0)
(setvar "CMDECHO" 0) (setvar "FILEDIA" 0) (setvar "CMDDIA" 0) (setvar "EXPERT" 5)
(setq *acb-logfile* "…/log/lisp/<id>/<file>.log")
(load "…/script/acb-common.lsp")
(load "…/script/<module>.lsp")           ; one or more
(setq *acb-params* '<datum>)             ; quoted association list
(<entry>)                                ; e.g. (acb:m03-run)
```

`datum` serialization (Python → AutoLISP literal), used only in quoted context:

- `None`→`nil`; `True`→`T`; `False`→`nil`; int/float→literal; str→escaped `"..."`
  (paths use forward slashes; `\`→`\\`, `"`→`\"`).
- `list`→`(a b c)`; `dict`→`((KEY . v) …)` with **UPPERCASED symbol keys**.

LISP reads values with `(acb:param 'KEY default)` = `(cdr (assoc 'KEY *acb-params*))`.
Base params always present: `MODULE, SOURCE, REL, OUTPUT, OUTPUT_DIR, MODE,
TARGET, SAVE`. Module config JSON keys are merged in (uppercased). Chinese values
(layer names, tags, replacement text) pass through fine.

## 8. Shared LISP library `acb-common.lsp` (API contract)

- `(acb:param key def)` / `(acb:param-str key def)` / `(acb:has key)` /
  `(acb:aget key alist)` — parameter/alist access.
- `(acb:log msg)` — append timestamped line to `*acb-logfile*`.
- `(acb:die msg)` — set `*acb-failed*`, log, raise a catchable error → FAIL.
- `(acb:main 'worker-symbol)` — wrap a module body: reset state, run under
  `vl-catch-all-apply`; on success `(acb:save)` (QSAVE if `SAVE`) + emit
  `ACB-STATUS OK`; on error/`acb:die` emit `ACB-STATUS FAIL <reason>`.
- `(acb:layout-names)` — paper-space layout names via `ACAD_LAYOUT` dict.
- `(acb:ss->list ss)` — selection set → ename list (nil-safe); iterate with
  `foreach`.
- Entity helpers: `(acb:ent-str ename code)`, `(acb:ent-set ename code value)`,
  `(acb:block-name ename)`, `(acb:block-attributes ename)` → `((TAG . attrib-ename)…)`,
  `(acb:att-value att)`, `(acb:att-put att val)`.
- String helpers: `(acb:wild str pat)` (wcmatch), `(acb:str-replace str old new)`.

Each module defines `(acb:mNN-body …)` (the logic) and
`(defun acb:mNN-run () (acb:main 'acb:mNN-body))` (the entry). Module bodies read
`*acb-params*`, so m10 can call other modules' bodies directly.

## 9. Module specifications & config schemas

All config files live in `config/<name>.json` and carry a leading `_comment`.
**Do not translate example domain values** (Chinese layer/block patterns, tag
names) — they must match real Chinese CAD content.

### 9.1 m01 — Batch print / PDF export (read-only, out_suffix=.pdf)
`config/plot_styles.json`:
```json
{ "DEVICE":"DWG To PDF.pc3", "CTB_COLOR":"acad.ctb", "CTB_MONO":"monochrome.ctb",
  "MONO":true, "PAPER":"", "FIT":true, "ORIENT":"_Landscape",
  "PLOT_AREA":"_Extents", "NAME_TAG":"图号" }
```
For each layout, run `-PLOT`; name PDF by `NAME_TAG` attribute value else
`<dwg>-<layout>.pdf`; verify a non-empty PDF exists (else `acb:die`).
**`-PLOT` answer order calibrated for AutoCAD 2027** (no "shade plot" prompt):
Detailed=Yes → layout → device → paper("") → units(_Millimeters) → orientation →
upside-down(_No) → area → scale(_Fit|1=1) → offset(_Center) → plot-styles(_Yes) →
ctb → lineweights(_Yes) → **scale-lineweights(_No)** → **plot-paperspace-first(_No)**
→ **hide-paperspace-objects(_No)** → filename → save-to-pagesetup(_No) → proceed(_Yes).

### 9.2 m02 — Version convert (convert)
`config/version_convert.json`:
```json
{ "TARGET_VERSION":"2018", "TO_DXF":false, "DXF_PRECISION":"16" }
```
`SAVEAS` to OUTPUT; if `TO_DXF`, change extension to `.dxf`. `SAVEAS` prompt order
is version-specific (not yet field-verified — validate on target version).

### 9.3 m03 — Repair & purge (modify)
`config/repair.json`:
```json
{ "AUDIT":true, "PURGE_ALL":true, "PURGE_ROUNDS":3, "PURGE_REGAPPS":true, "BIND_XREFS":false }
```
`AUDIT Yes` → optional `-XREF Bind *` → N rounds of `-PURGE All/Zero/Empty` →
optional `-PURGE Regapps`.

### 9.4 m04 — Layer standardization (modify)
`config/layer_standard.json`:
```json
{ "LINFILE":"acad.lin", "PURGE_EMPTY":true,
  "MAP":[{ "FROM":"*墙*","TO":"A-WALL","COLOR":7,"LINEWEIGHT":0.35,"LINETYPE":"Continuous" }],
  "FREEZE":[], "LOCK":["A-GRID"], "OFF":[] }
```
Walk the layer table; for each `MAP` entry, wildcard-match `FROM`, rename to `TO`
(via `-LAYER Rename`), set color/lineweight/linetype; apply FREEZE/LOCK/OFF by
wildcard (set current layer to `0` before OFF); optional purge empty layers.

### 9.5 m05 — Title block attribute edit (modify, param_hook)
`config/field_mapping.json` (**lowercase keys**, read by Python hook):
```json
{ "data_source":"", "key_column":"文件名", "match_by":"filename",
  "block_filter":"*", "blank_overwrite":false,
  "global_fields":{ "项目名称":"示例工程项目", "审核人":"张三" },
  "columns":["图号","图名","版本","设计人","日期"] }
```
Python `titleblock_data.hook` reads Excel/CSV, matches the drawing by
`key_column` (filename stem), merges `global_fields` + row → injects
`FIELDS` (list of `[tag,value]` string pairs) + `BLOCK_FILTER` + `BLANK_OVERWRITE`.
LISP iterates attributed INSERTs matching `BLOCK_FILTER`, sets attribute (group 1)
where tag ∈ FIELDS.

### 9.6 m06 — Text find & replace (modify)
`config/text_replace.json`:
```json
{ "RULES":[{ "FIND":"未命名","REPLACE":"待定","MATCH":"substr" }],
  "STYLE":"", "HEIGHT":0, "COLOR":0, "SPACE":"all" }
```
`MATCH` ∈ substr/exact/wild. Apply to TEXT/MTEXT + attributes; content is DXF
group 1. `STYLE`(7)/`HEIGHT`(40)/`COLOR`(62) unify formatting; empty/0 = no change.
`SPACE` ∈ all/model/paper (filter by DXF 410).

### 9.7 m07 — Xref handling (modify)
`config/xref.json`:
```json
{ "ACTION":"reload", "NAME_FILTER":"*", "PATH_MAP":[{ "NAME":"*","NEWPATH":"" }] }
```
`ACTION` ∈ reload/bind/detach/unload/path. Enumerate xref blocks via `tblnext
"BLOCK"` (flag bit 4). `path` uses `PATH_MAP`; others filter by `NAME_FILTER`.

### 9.8 m08 — Data extraction (read-only, finalize→Excel)
`config/extract_fields.json`:
```json
{ "META_TAGS":["图号","图名","比例","设计人","日期"],
  "COUNT_ENTITIES":["INSERT","LINE","LWPOLYLINE","TEXT","MTEXT","DIMENSION"],
  "DETAIL_BLOCK":"*门窗*", "DETAIL_TAGS":["编号","宽度","高度","数量","备注"] }
```
Write one `<drawing>.acbdata` (tab-separated) per drawing to `output/`:
`#META\tFile=…\tLayouts=N\t<tag>=…\t<ETYPE>_count=N`, then optional
`#HEAD`/`#ROW` detail rows from `DETAIL_BLOCK`. Python `extract_excel.finalize`
scans all `.acbdata`, produces `output/_reports/` (Excel via openpyxl, else CSV):
a drawing index + a merged detail list. **Read-only; never save the drawing.**

### 9.9 m09 — Layout & style cleanup (modify)
`config/cleanup.json`:
```json
{ "DELETE_LAYOUTS":[], "DELETE_EMPTY_LAYOUTS":false, "PURGE_STYLES":true,
  "VARS":{ "LTSCALE":1.0, "PSLTSCALE":1, "MSLTSCALE":1 } }
```
Switch to `Model`; delete layouts by wildcard and/or empty; purge style
resources; set system variables from `VARS`.

### 9.10 m10 — Compliance + pipeline (modify)
Loads m03/m04/m06/m09 + m10. `config/pipeline.json`:
```json
{ "STEPS":{ "CLEANUP":true,"REPAIR":true,"LAYER":true,"TEXT":false,"CHECK":true },
  "…m03/m04/m06/m09 params…":"…",
  "CHECK":{ "REQUIRED_LAYERS":["A-WALL","A-GRID","0"], "FORBID_LAYERS":["*TEMP*"], "INSUNITS":4 } }
```
Run enabled steps in order: cleanup(m09)→repair(m03)→layer(m04)→text(m06)→
compliance-check. The check writes `<drawing>.compliance.txt`
(`Compliance result: PASS/FAIL`, units mismatch, missing/forbidden layers).

## 10. `config/settings.json` (global run parameters)

```json
{ "accoreconsole_path":"", "input_dir":"input", "output_dir":"output",
  "backup_dir":"backup", "log_dir":"log", "recursive":true, "backup_enabled":true,
  "overwrite_source":false, "timeout_seconds":600, "max_workers":1, "resume":true,
  "min_acad_version":2014, "product":"", "language":"", "script_encoding":"utf-8" }
```
`accoreconsole_path` empty → auto-probe `C:/Program Files/Autodesk/AutoCAD */`.
Any key is overridable at runtime via CLI `--set key=value` or GUI fields.

## 11. CLI

```
python -m acbatch list                     # list modules
python -m acbatch doctor                    # check env + folders
python -m acbatch gui                       # launch GUI
python -m acbatch run <id> [--dry-run]      # run a module
python -m acbatch run <id> --set key=value  # override settings (repeatable)
python -m acbatch reset <id>                # clear resume state
```
Stdout is forced to UTF-8. Exit code 2 if any file failed.

## 12. GUI specification (tkinter)

- **Default language English**; a **Language switcher** (top-right) toggles
  **English / 中文 / 日本語 / 한국어** at runtime. All labels, buttons, module
  names, mode words, status text, and the in-app Help are localized via a `TR`
  table. Chosen language is remembered.
- **Per-run folder selection (required):** Input / Output / Backup are chosen
  interactively via *Browse…* each run — **not hard-coded** in code or config.
  `accoreconsole.exe` path is also browsable (blank = auto-detect).
- **Options:** back up originals, recurse, resume, overwrite source (danger),
  dry run, workers, timeout per file.
- **Buttons:** Run, Stop (cancel between files), Check env (doctor), Clear resume
  state, Edit module config (opens `config/<module>.json`), Open output folder,
  Help (localized quick guide).
- **Live log:** the job runs on a background thread; a `logging.Handler` pushes
  records into a `queue.Queue`, and the UI drains it via `root.after` polling.
  Under `pythonw` `sys.stderr` may be `None` — the Reporter must skip the console
  handler in that case.
- **State persistence:** last language, folders, module, and options are saved to
  `config/.gui_state.json` (gitignored).
- Launch also via double-click `启动界面.pyw` (pythonw, no console).

## 13. Coding conventions & constraints (for extension)

- **All code comments and docstrings in English.** Operator-facing log/print/
  error messages in English. GUI user-facing text via the `TR` i18n table.
- **Never** reintroduce COM/`vla-*`, `(layoutlist)`, or lambda-as-callable — see
  §6.
- **Never translate domain data** compared against drawings: layer/block
  wildcard patterns, attribute tags, command tokens (`_.-PLOT`, `_All`, …), DXF
  codes, and the `ACB-STATUS`/`#META`/`#HEAD`/`#ROW` markers.
- A module = one `config/<name>.json` + one/more `script/*.lsp` + a `Module`
  entry in `acbatch/modules/__init__.py`. Optional `param_hook` (per-drawing
  Python injection) and `finalize` (post-batch aggregation).
- Preserve the status protocol (`ACB-STATUS OK`/`FAIL <reason>`) and the
  read-only/modify/convert mode contract.

## 14. Change history (original spec → subsequent requests)

1. **Original spec:** headless AutoCAD batch tool on accoreconsole+AutoLISP+SCR;
   10 business needs → 10 modules; fixed directory layout; Python/Go/bat
   orchestrator.
2. **Change: orchestrator = Python; implement full skeleton + all 10 modules.**
3. **Real-machine adaptation (verified on AutoCAD 2027):** UTF-16LE decode,
   `SECURELOAD 0`, drop COM → pure DXF entity API, dict-based layout enum,
   `ss->list`+`foreach`, `stdin=DEVNULL`, calibrated `-PLOT` sequence. (§6)
4. **Change: GUI** (tkinter) with **interactive per-run folder selection** (not
   hard-coded).
5. **Change: English-first codebase** — all comments/docstrings + operator log/
   report strings translated to English (domain data preserved).
6. **Change: GUI i18n** — English default + 中文/日本語/한국어 switcher.
7. **Change: simple help document** — `HELP.md` + localized in-app Help dialog.

## 15. Verification status & acceptance criteria

Verified on AutoCAD 2027 accoreconsole:

- m03/m08/m10 (m10 exercises m04/m06/m09 logic), m01 (PDF produced), m04 (rename
  confirmed) run end-to-end; resume skips done files; per-file isolation works.
- GUI constructs; language switch verified across all four languages; a full GUI
  run path (thread+queue+orchestrator) verified for m08.

Acceptance criteria for any reimplementation:

1. Headless; no CAD window. 2. Per-file error/timeout does not abort the batch.
3. Complete traceable logs + JSON report + error list. 4. Originals unchanged
(unless `overwrite_source`); backups present. 5. Resume, concurrency, custom
params. 6. Modules run standalone or as a pipeline. 7. GUI: English default,
4-language switch, per-run folder pickers, live log, Stop. 8. English codebase.

## 16. Not yet field-verified (validate on your target)

- m02 `SAVEAS` and any non-2027 `-PLOT` prompt sequences.
- m05/m06/m07 on real production drawings with the intended block/attribute
  schemas.
- Excel report labels/sheet names are currently Chinese (report *content*, not
  code); localize if required.
