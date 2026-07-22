# Architecture

High-level view. Authoritative behavior is in [DEVELOPMENT.md](../DEVELOPMENT.md) §5–§8.

## System context

```mermaid
flowchart TB
  subgraph user["Operators"]
    gui["Tkinter GUI"]
    cli["python -m acbatch"]
  end
  subgraph py["Python orchestrator (acbatch/)"]
    orch["Orchestrator"]
    scrgen["scriptgen"]
    resume["ResumeState"]
    report["Reporter"]
  end
  subgraph cad["AutoCAD headless"]
    acc["accoreconsole.exe"]
    lisp["acb-common.lsp + mNN .lsp"]
  end
  fs["DWG tree input/ backup/ output/ log/"]
  gui --> orch
  cli --> orch
  orch --> scrgen
  orch --> resume
  orch --> report
  orch -->|"per-file .scr"| acc
  acc --> lisp
  acc --> fs
  orch --> fs
```

## Per-drawing sequence

```mermaid
sequenceDiagram
  participant O as Orchestrator
  participant R as ResumeState
  participant S as scriptgen
  participant A as accoreconsole
  participant L as AutoLISP
  O->>R: is_done(key, source)?
  alt already done
    R-->>O: skip
  else pending
    O->>O: backup → prepare target (mode)
    O->>S: build_run_script(params)
    O->>A: /i drawing /s scr
    A->>L: load + (acb:mNN-run)
    L-->>A: ACB-STATUS OK/FAIL
    A-->>O: stdout UTF-16LE
    O->>O: parse_acb_status
    O->>R: mark_done on success
  end
```

## Run modes (which file is opened)

| Mode | Opens | Saves drawing? | Typical modules |
|------|--------|----------------|-----------------|
| `readonly` | Source | No | m01, m08 |
| `modify` | Copy under `output/` (mirrored path) | QSAVE on copy | m03–m07, m09, m10 |
| `convert` | Source | SAVEAS to `output/` | m02 |

`overwrite_source=true` is an escape hatch: **modify** can target the original path.

## Module m10 pipeline (in-process LISP)

m10 loads libraries for m03, m04, m06, m09 and runs enabled steps from
`config/pipeline.json` inside one accoreconsole invocation per drawing:

```mermaid
flowchart LR
  s09["cleanup m09"]
  s03["repair m03"]
  s04["layer m04"]
  s06["text m06 optional"]
  chk["compliance check"]
  s09 --> s03 --> s04 --> s06 --> chk
```

## Data flow: module m08

1. LISP writes `output/<rel>.acbdata` (tab-separated, `#META` / `#ROW` markers).
2. Python `extract_excel.finalize` scans all jobs after the batch.
3. Aggregated report lands in `output/_reports/` (`.xlsx` or `.csv`).

## Extension points

| Hook | Where | Example |
|------|--------|---------|
| `Module` registry | `acbatch/modules/__init__.py` | New module id |
| `param_hook` | Python callable on `Module` | m05 Excel row → `FIELDS` |
| `finalize` | Post-batch Python | m08 Excel merge |
| `*acb-params*` | Generated `.scr` | All LISP reads config |

See [ADDING_A_MODULE.md](ADDING_A_MODULE.md).