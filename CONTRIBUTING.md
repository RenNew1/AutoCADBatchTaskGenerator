# Contributing

Thanks for helping improve AutoCAD Batch Task Generator. This repo is also meant as a **reference
implementation** — keep changes focused and documented.

## Prerequisites

- Windows with AutoCAD 2014+ (`accoreconsole`) for integration checks
- Python 3.9+
- For automated tests only: `pip install -e ".[dev]"`

## Workflow

1. Fork / branch from `main`.
2. Make changes; match existing style (English comments; GUI strings via `TR` in `gui.py`).
3. Run `pytest` (required for Python/orchestrator changes).
4. If you touch LISP or `-PLOT`/`SAVEAS` flows, run at least one manual module test — see [docs/TESTING.md](docs/TESTING.md).
5. Update [CHANGELOG.md](CHANGELOG.md) under **Unreleased** for user-visible changes.
6. Open a pull request with a short summary and test evidence (pytest output or manual module id).

## Code conventions

- **Do not** reintroduce COM/`vla-*`, `(layoutlist)`, or unsafe path concatenation from untrusted input.
- **Do not** translate Chinese layer/tag examples in `config/*.json` unless they are demo-only.
- New module → follow [docs/ADDING_A_MODULE.md](docs/ADDING_A_MODULE.md) and update DEVELOPMENT §9.
- Fixed architecture decisions: [DEVELOPMENT.md](DEVELOPMENT.md) §2 — discuss before changing.

## Commits

Prefer clear subjects: `fix:`, `feat:`, `docs:`, `test:` (optional prefix). One logical change per commit when possible.

## What we will not merge without discussion

- Switching away from accoreconsole + AutoLISP core
- Default `overwrite_source=true`
- Committing customer DWGs or credentials in `config/.gui_state.json`