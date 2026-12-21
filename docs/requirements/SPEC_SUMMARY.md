# Requirements overview (TOP-10 → modules)

Condensed from the original internal requirements specification for enterprise AutoCAD
batch processing. Full rebuild detail is in [DEVELOPMENT.md](../../DEVELOPMENT.md).

## Non-functional requirements

1. **Headless** — accoreconsole only; no interactive CAD window.
2. **Resilience** — per-file failure isolation; timeouts recorded, batch continues.
3. **Observability** — timestamped logs, JSON report, error list, LISP logs.
4. **Safety** — backup before processing; default no in-place edit.
5. **Scale** — configurable concurrency; resume by file fingerprint.
6. **Modularity** — ten standalone modules; m10 composes a subset.

## Functional requirements → modules

| # | Business need | Module | Mode |
|---|---------------|--------|------|
| 1 | Batch plot / PDF export with styles and naming | m01 | read-only |
| 2 | DWG/DXF version conversion | m02 | convert |
| 3 | AUDIT + PURGE cleanup | m03 | modify |
| 4 | Enterprise layer standard | m04 | modify |
| 5 | Title block attributes from spreadsheet | m05 | modify |
| 6 | Text find/replace and style unify | m06 | modify |
| 7 | Xref reload/bind/path fix | m07 | modify |
| 8 | Extract metadata and BOQ to Excel | m08 | read-only |
| 9 | Layout and style housekeeping | m09 | modify |
| 10 | Compliance pipeline + report | m10 | modify |

## Fixed technical constraints

- Orchestrator: **Python 3.9+** (stdlib core).
- CAD side: **AutoLISP** via generated SCR; no COM in accoreconsole.
- Minimum AutoCAD **2014**.
- Directory contract: `script/`, `scr/`, `config/`, `log/`, `output/`, `backup/`, `input/`.

## Out of scope (unless extended)

- Mac/Linux AutoCAD (accoreconsole path assumptions are Windows).
- Real-time collaboration or drawing checkout.
- Replacing Vault / PDM workflow (batch tool only).

## Acceptance (product level)

A release is acceptable when:

1. Doctor detects accoreconsole on a reference machine.
2. Modules in scope for that release pass manual checklist in [TESTING.md](../TESTING.md).
3. GUI runs module with live log and stop; four UI languages switch.
4. Resume and backup behave as documented on a multi-file folder.