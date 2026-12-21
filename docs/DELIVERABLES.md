# Output reference

What a batch run produces, where files land, and how to read the reports.

## Repository layout (operational)

| Path | Content |
|------|---------|
| `output/` | Processed DWG copies, PDFs, `.acbdata`, compliance text |
| `output/_reports/` | m08 aggregated Excel/CSV |
| `backup/` | Timestamped copies of originals (when backup enabled) |
| `log/` | Audit trail for the run |

`input/` is never modified unless `overwrite_source=true`.

## Per-run log bundle

After `python -m acbatch run <module>`:

| File pattern | Content |
|--------------|---------|
| `log/<module>_<timestamp>.log` | INFO/WARNING/ERROR stream |
| `log/<module>_<timestamp>.report.json` | Counts + per-file `ok`/`failed`/`skipped` + elapsed |
| `log/<module>_<timestamp>.errors.log` | Subset: failures only |
| `log/.run/<module>/*.scr` | Generated accoreconsole scripts (replay/debug) |
| `log/lisp/<module>/*.log` | LISP-side detail |
| `log/.state/<module>.json` | Resume fingerprints (operational state, not legal record) |

### report.json shape (conceptual)

- `module`, `started`, `elapsed_seconds`
- `summary`: `{ "ok", "failed", "skipped" }`
- `files`: list of `{ "key", "status", "message", "elapsed_seconds", "output"? }`

Use this file for dashboards or sign-off (“N drawings OK, M failed”).

## Module-specific outputs

| Module | Primary outputs |
|--------|-----------------|
| m01 | PDFs mirroring input paths |
| m02 | DWG/DXF under `output/` |
| m03–m07, m09–m10 | Modified DWG under `output/` |
| m08 | `.acbdata` per drawing + `_reports` workbook |
| m10 | Above + `<drawing>.compliance.txt` |

## Sharing results with your team

Suggested zip when handing results to a reviewer or downstream team:

1. `output/` (results)
2. `log/<module>_<timestamp>.report.json`
3. `log/<module>_<timestamp>.errors.log` (if any failures)
4. Optional: `backup/` if you need proof of preservation

Exclude `log/.run/` and `.state/` unless the recipient must replay scripts.

## Documentation shipped with the software

- [HELP.md](../HELP.md) — operators
- [CONFIG_GUIDE.md](CONFIG_GUIDE.md) — administrators
- [TROUBLESHOOTING.md](TROUBLESHOOTING.md) — support
