# Troubleshooting

Symptom → likely cause → what to check. Always reproduce on **one file** with `max_workers=1`
first.

## Installation and doctor

| Symptom | Cause | Action |
|---------|--------|--------|
| `accoreconsole.exe not found` | Path not installed or non-standard | Set `accoreconsole_path` in `config/settings.json` or GUI Browse |
| Version below minimum | Older than 2014 | Install supported AutoCAD; adjust only if you accept risk |
| Python import errors | Wrong cwd / no venv | Run from repo root; `python -m acbatch` |

## LISP load failures

| Symptom | Cause | Action |
|---------|--------|--------|
| `File load canceled` | SECURELOAD / trust | Open `log/.run/<module>/*.scr`; first line must be `(setvar "SECURELOAD" 0)` |
| `error: bad function` on load | Syntax or missing dependency | Read `log/lisp/<module>/*.log`; verify `(load)` paths use forward slashes |
| Chinese layer names wrong | Script encoding | Set `"script_encoding": "mbcs"` in `settings.json` on GBK Windows if UTF-8 scr garbles names |

## All files fail with no clear LISP error

| Symptom | Cause | Action |
|---------|--------|--------|
| `No status marker returned` | Crash, corrupt DWG, or **wrong stdout decoding** | Confirm `acbatch/accore.py` UTF-16LE decode; search combined output for `ACB-STATUS` in `.log` |
| Every file times out | Drawing huge / command blocking | Raise `timeout_seconds`; check LISP log for hung command |
| Exit code non-zero, no FAIL line | accoreconsole aborted before LISP | Run the same `.scr` manually in accoreconsole once |

## Module-specific

### m01 PDF

| Symptom | Cause | Action |
|---------|--------|--------|
| Empty or missing PDF | Wrong `-PLOT` answers for your CAD year | Compare echo in `log/lisp/m01/` with [DEVELOPMENT.md](../DEVELOPMENT.md) §9.1; adjust `m01-plot-pdf.lsp` |
| Wrong paper / orientation | `plot_styles.json` | `PAPER`, `ORIENT`, `CTB_*`, `MONO` |

### m02 version convert

| Symptom | Cause | Action |
|---------|--------|--------|
| SAVEAS dialog mismatch | Version-specific prompts | Not fully verified except mechanism; capture transcript and patch `m02-version-convert.lsp` |

### m05 title block

| Symptom | Cause | Action |
|---------|--------|--------|
| No attributes updated | Tag names ≠ drawing | `columns` / tags must match block attributes exactly (often Chinese) |
| No row match | Excel key column | `key_column`, `match_by: filename`; see [examples/m05-sample.csv](../examples/m05-sample.csv) |

### m07 xref

| Symptom | Cause | Action |
|---------|--------|--------|
| Broken paths remain | `PATH_MAP` empty or wrong filter | `xref.json` `ACTION`, `PATH_MAP`, `NAME_FILTER` |

## Resume and output paths

| Symptom | Cause | Action |
|---------|--------|--------|
| Files skipped unexpectedly | Resume fingerprint unchanged | `python -m acbatch reset m03` or GUI “Clear resume state” |
| Output not where expected | Relative mirror under `output_dir` | Check `OUTPUT` in generated scr params; GUI output folder |

## GUI

| Symptom | Cause | Action |
|---------|--------|--------|
| Double-click `.pyw` does nothing | `pythonw` not on PATH | Install Python with launcher; use `python -m acbatch gui` |
| Log stops updating | Thread / exception | Run same module from CLI to see stderr |

## Getting help from logs

Per run (under `log/`):

- `<module>_<timestamp>.log` — human trace
- `<module>_<timestamp>.report.json` — per-file status
- `<module>_<timestamp>.errors.log` — failures only
- `log/lisp/<module>/` — LISP detail

Attach those three top-level artifacts (redact paths/customer names) when asking for support.