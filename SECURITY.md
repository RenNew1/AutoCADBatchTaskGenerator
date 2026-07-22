# Security

## Threat model (practical)

This tool runs **local batch jobs** on trusted engineering workstations. It is not a network service.
Main risks are **data loss** and **unsafe paths**, not remote exploitation.

## Sensitive settings

| Setting | Risk |
|---------|------|
| `overwrite_source=true` | **Destructive:** modifies originals in place. Default is `false`. |
| `input_dir` / CLI `--set` | Only point at directories you trust; the orchestrator reads and copies all matching DWGs. |
| `accoreconsole_path` | Must be the genuine Autodesk binary; avoid substituted executables on shared machines. |

## Paths and subprocess

- Drawing paths come from configured input directories and discovery — not from remote HTTP input.
- accoreconsole is invoked with explicit `/i` and `/s` arguments; scripts are generated under `log/.run/`.
- Do not pass unvalidated user web input into `input_dir` in any wrapper service you build on top.

## Secrets

- No API keys are required for core operation.
- Optional `ANTHROPIC_API_KEY` applies only if you use separate image/vision tooling — not part of this repo’s default CLI.
- Never commit `.env`, customer paths in `.gui_state.json`, or license files.

## Dependencies

- Core: Python stdlib.
- Optional: `openpyxl` — pin versions in `requirements.txt`; run `pip audit` periodically.

## Reporting issues

For this GitHub repo, open a **private** security discussion with the maintainer if you find a way to
achieve arbitrary code execution **through this repository’s intended CLI/GUI** (not through AutoCAD itself).

AutoCAD and LISP execution are inherently powerful: anyone who can run this tool can already run accoreconsole with arbitrary SCR — treat workstation access accordingly.