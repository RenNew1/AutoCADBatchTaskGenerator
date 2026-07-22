# Guidance for AI coding agents

This repository is a **reference implementation** of a headless AutoCAD batch processor.
Read this before making multi-file changes.

## Read first

1. [DEVELOPMENT.md](DEVELOPMENT.md) — authoritative behavior, especially **§6 accoreconsole constraints**.
2. [docs/ADDING_A_MODULE.md](docs/ADDING_A_MODULE.md) — if adding modules.
3. [docs/TESTING.md](docs/TESTING.md) — run `pytest` after Python edits.

## Hard rules (do not violate)

- Execution stack stays **accoreconsole + AutoLISP**; SCR only bootstraps loads.
- **No COM / ActiveX** (`vla-*`, `vlax-get-acad-object`) in LISP.
- Generated SCR must set **`SECURELOAD` 0** before `(load ...)`.
- Decode accoreconsole output as **UTF-16LE** when appropriate (`acbatch/accore.py`).
- Subprocess: **`stdin=DEVNULL`** for accoreconsole children.
- Status protocol: LISP emits `ACB-STATUS OK` or `ACB-STATUS FAIL <reason>`; Python uses `parse_acb_status`.
- **Do not translate** Chinese layer names, attribute tags, or customer Excel column names in configs unless they are fictional demo data.

## Project layout

- `acbatch/` — Python orchestrator (CLI, GUI, scriptgen, resume).
- `script/` — `acb-common.lsp` + `m01`…`m10` module LISP.
- `config/` — `settings.json` + per-module JSON (domain data).
- `log/`, `output/`, `backup/`, `input/` — runtime data (gitignored contents).

## Safe change patterns

- Pure Python helpers → add unit tests in `tests/`.
- New module → registry in `acbatch/modules/__init__.py` + LISP + `config/*.json` + docs table rows.
- GUI strings → extend `TR` in `gui.py` for all four languages.
- Version-specific CAD dialogs → document in DEVELOPMENT §9 and TROUBLESHOOTING.

## Avoid

- Replacing tkinter with heavy deps without an explicit user request.
- Committing `config/.gui_state.json`, customer DWGs, or `__pycache__/`.
- `overwrite_source=true` as default.
- Broad refactors unrelated to the user’s task.

## Verify

```powershell
pytest
python -m acbatch doctor
python -m acbatch run m08 --dry-run
```