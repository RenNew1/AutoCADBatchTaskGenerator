# Configuration guide

Two layers:

1. **`config/settings.json`** — global run: folders (defaults), backup, resume, workers, timeout, accoreconsole path.
2. **`config/<module>.json`** — business rules per module.

GUI **Browse** fields override input/output/backup each run (stored in `config/.gui_state.json`, gitignored).
CLI: `python -m acbatch run m03 --set input_dir=D:/dwgs`.

## settings.json

| Key | Default | Meaning |
|-----|---------|---------|
| `accoreconsole_path` | `""` | Empty = auto-detect newest AutoCAD under Program Files |
| `input_dir` | `input` | Relative to repo root unless absolute |
| `output_dir` | `output` | Results mirror input relative paths |
| `backup_dir` | `backup` | Copies of sources before processing |
| `log_dir` | `log` | Run logs, `.state`, generated `.scr` |
| `recursive` | `true` | Include subfolders |
| `backup_enabled` | `true` | Copy to backup before each file |
| `overwrite_source` | `false` | **Danger:** modify in place when mode is `modify` |
| `timeout_seconds` | `600` | Per-file accoreconsole limit |
| `max_workers` | `1` | Parallel accoreconsole processes |
| `resume` | `true` | Skip unchanged files with prior success |
| `min_acad_version` | `2014` | Refuse older detected year |
| `product` / `language` | `""` | Optional accoreconsole `/product` and `/l` |
| `script_encoding` | `utf-8` | Generated `.scr` encoding; try `mbcs` if Chinese paths/layers break |

See [examples/minimal/settings-snippet.json](../examples/minimal/settings-snippet.json).

## Module configs (file → module)

| File | Module | Purpose |
|------|--------|---------|
| `plot_styles.json` | m01 | PC3, CTB, mono, layout PDF naming |
| `version_convert.json` | m02 | Target DWG year, DXF export |
| `repair.json` | m03 | AUDIT, PURGE rounds, bind xrefs |
| `layer_standard.json` | m04 | Layer rename map, freeze/lock/off |
| `field_mapping.json` | m05 | Excel/CSV → title block tags |
| `text_replace.json` | m06 | Find/replace rules, style unify |
| `xref.json` | m07 | reload/bind/path map |
| `extract_fields.json` | m08 | META tags, entity counts, detail block |
| `cleanup.json` | m09 | Delete layouts, purge styles, sysvars |
| `pipeline.json` | m10 | Step toggles + nested params + CHECK rules |

Each file should include `"_comment"` for humans. **Do not translate** Chinese layer/tag examples if they must match live drawings.

### m05 data source

```json
{
  "data_source": "examples/m05-sample.csv",
  "key_column": "文件名",
  "match_by": "filename",
  "columns": ["图号", "图名", "版本", "设计人", "日期"],
  "global_fields": { "项目名称": "示例工程" }
}
```

Path can be absolute or relative to repo root when running from repo root.

### m04 layer map (minimal)

```json
{
  "MAP": [
    { "FROM": "*墙*", "TO": "A-WALL", "COLOR": 7, "LINEWEIGHT": 0.35, "LINETYPE": "Continuous" }
  ],
  "PURGE_EMPTY": true
}
```

Full schemas: [DEVELOPMENT.md](../DEVELOPMENT.md) §9.

## Editing from GUI

**Edit module config** opens `config/<config_name>.json` in the default editor for that file type.