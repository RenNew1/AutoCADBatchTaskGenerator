# Documentation index

Use this map to find the right document. The repo is designed as a **full-stack example** of
building a headless AutoCAD batch tool (Python orchestrator + AutoLISP + accoreconsole).

## I want to…

| Goal | Read |
|------|------|
| Understand what the product does and run it | [../README.md](../README.md) (中文总览) · [QUICKSTART_5MIN.md](QUICKSTART_5MIN.md) · [../HELP.md](../HELP.md) |
| Operate the GUI / CLI day to day | [../HELP.md](../HELP.md) · [CONFIG_GUIDE.md](CONFIG_GUIDE.md) · [TROUBLESHOOTING.md](TROUBLESHOOTING.md) |
| Rebuild or extend the system | [../DEVELOPMENT.md](../DEVELOPMENT.md) (authoritative spec) · [ARCHITECTURE.md](ARCHITECTURE.md) |
| Learn *how we built it* (case study) | [CASE_STUDY.md](CASE_STUDY.md) |
| Add an 11th module | [ADDING_A_MODULE.md](ADDING_A_MODULE.md) |
| Test without guessing | [TESTING.md](TESTING.md) |
| Understand run outputs and reports | [DELIVERABLES.md](DELIVERABLES.md) · [requirements/SPEC_SUMMARY.md](requirements/SPEC_SUMMARY.md) |
| Package or distribute | [PACKAGING.md](PACKAGING.md) |
| Contribute / security | [../CONTRIBUTING.md](../CONTRIBUTING.md) · [../SECURITY.md](../SECURITY.md) |
| Translate the GUI | [I18N.md](I18N.md) |
| Let an AI agent work safely on the repo | [../AGENTS.md](../AGENTS.md) |

## Document roles

- **README.md** — Product overview, quick start, module table (Chinese; primary entry for stakeholders).
- **DEVELOPMENT.md** — Single source of truth for implementers: orchestrator flow, LISP contract,
  config schemas, accoreconsole constraints, GUI spec, acceptance criteria.
- **HELP.md** — End-user manual (English).
- **docs/** — Teaching, operations, and engineering companions that should not bloat DEVELOPMENT.md.

## Examples

- [../examples/minimal/README.md](../examples/minimal/README.md) — Minimal settings overrides.
- [../examples/m05-sample.csv](../examples/m05-sample.csv) — Sample title-block data for module m05.