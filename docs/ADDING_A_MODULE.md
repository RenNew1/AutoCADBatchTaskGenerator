# Adding a new module (e.g. m11)

Follow this cookbook. Normative contracts live in [DEVELOPMENT.md](../DEVELOPMENT.md) §7–§9 and §13.

## 1. Name the capability

Decide:

- **id** — `m11` (lowercase, matches file prefix).
- **mode** — `readonly` | `modify` | `convert`.
- **out_suffix** — e.g. `.pdf`, `.dxf`, or `None` for `.dwg`.
- **entry** — LISP function, convention `acb:m11-run`.

## 2. Configuration

Create `config/my_feature.json`:

```json
{
  "_comment": "Module m11 example parameters",
  "SAMPLE_FLAG": true
}
```

Keys are merged into `*acb-params*` as **uppercase** symbols on the LISP side.

## 3. AutoLISP

Create `script/m11-my-feature.lsp`:

```lisp
(defun acb:m11-body ()
  (acb:log "m11 starting")
  ;; Read (acb:param 'SAMPLE_FLAG nil)
  ;; Use acb:layout-names, entity helpers from acb-common.lsp — no COM
)

(defun acb:m11-run ()
  (acb:main 'acb:m11-body))
```

Rules:

- Wrap work in `acb:main` so success/failure emits `ACB-STATUS`.
- On fatal issues call `(acb:die "reason")`.
- Do not use `vla-*`, `(layoutlist)`, or lambdas passed to `apply`.

## 4. Register in Python

Edit `acbatch/modules/__init__.py`:

```python
"m11": Module(
    id="m11",
    name="My new feature",
    description="…",
    lisp=["m11-my-feature.lsp"],
    entry="acb:m11-run",
    mode="modify",
    config_name="my_feature",
    # optional:
    # param_hook=my_hook,
    # finalize=my_finalize,
),
```

Optional hooks:

- **`param_hook(cfg, mcfg, job) -> dict`** — per-drawing injection (see m05).
- **`finalize(cfg, jobs, log_dir)`** — after all files (see m08).

## 5. GUI and CLI

No extra GUI code: `python -m acbatch list` and the GUI module dropdown read from `MODULES`.

Add localized module title in `acbatch/gui.py` `TR` tables under each language’s `"modules"` key
(if you want a polished label; English name still works).

## 6. Verify

```powershell
python -m acbatch doctor
python -m acbatch run m11 --dry-run --set input_dir=input
python -m acbatch run m11 --set input_dir=input --set max_workers=1
```

Inspect:

- `log/.run/m11/<file>.scr` — SECURELOAD, loads, `*acb-params*`, entry call.
- `log/lisp/m11/<file>.log` — LISP trace.
- Run log — `ACB-STATUS` outcome per file.

## 7. Document

- Add a row to README §5 and DEVELOPMENT §9.
- Add config section to [CONFIG_GUIDE.md](CONFIG_GUIDE.md).
- Add manual checklist lines to [TESTING.md](TESTING.md).

## 8. Pipeline reuse (optional)

m10 can call other modules’ **body** functions in-process. If m11 should be a pipeline step,
extend `m10-compliance-pipeline.lsp` and `config/pipeline.json` — keep step toggles explicit.