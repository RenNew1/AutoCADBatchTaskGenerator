# Testing

## Why there is no AutoCAD in CI

Integration tests require **Windows**, a licensed **accoreconsole**, and customer DWGs. CI runs only
**Python unit tests** that do not spawn CAD. Drawing behavior is validated manually (see checklist).

## Automated tests (no CAD)

From repo root:

```powershell
pip install -e ".[dev]"
pytest
```

| Area | Module | What is covered |
|------|--------|------------------|
| Param serialization | `acbatch.scriptgen.datum` | nil/T/strings/escaping/nested dict keys uppercased |
| Status protocol | `acbatch.status.parse_acb_status` | OK, FAIL, missing marker, timeout |
| UTF-16 decode | `acbatch.accore._decode` | Null-heavy UTF-16LE paths |
| Resume | `acbatch.resume.ResumeState` | fingerprint, mark_done, persistence |
| Script structure | `scriptgen.build_run_script` | SECURELOAD, `*acb-params*`, entry |

Run before every PR that touches orchestrator, scriptgen, or status parsing.

## Manual integration (requires accoreconsole)

Prerequisites:

- `python -m acbatch doctor` passes
- At least one known-good DWG in a private folder (do not commit customer files)

Procedure per module:

1. `python -m acbatch run <id> --dry-run --set input_dir=<folder>`
2. Single-file folder, `max_workers=1`, run module
3. Confirm expected artifacts under `output/` (or PDF for m01)
4. Open `log/<id>_*.report.json` — all `ok` or expected `failed`
5. Re-run with `resume=true` — file should `skipped`
6. `python -m acbatch reset <id>` — full rerun processes again

### Acceptance checklist (2027 baseline)

| Module | Pass criteria |
|--------|----------------|
| m01 | Non-empty PDF per layout under output tree |
| m02 | Output DWG/DXF opens in target version (verify on your year) |
| m03 | Smaller or equal size; AUDIT/PURGE no user prompts |
| m04 | Mapped layers renamed; geometry preserved |
| m05 | Attributes match spreadsheet for test drawing |
| m06 | Replacements applied; wildcard rules behave |
| m07 | Xref action completes; broken test case handled |
| m08 | `.acbdata` + `output/_reports/` aggregate |
| m09 | Layout/style cleanup per config |
| m10 | `.compliance.txt` + pipeline steps respect toggles |

Mark modules not run on your CAD year in your internal test log.

## Regression when AutoCAD version changes

1. Re-run m01 and capture `log/lisp/m01/` if PDF fails.
2. Re-run m02 on one file if SAVEAS prompts changed.
3. Full quick smoke: m03 + m08 + m10 on three representative drawings.

## Adding tests

- Pure functions → `tests/test_*.py`
- Do not commit binary DWGs without license clearance; use local `input/` only.