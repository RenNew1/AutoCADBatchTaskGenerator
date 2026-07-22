# Packaging and distribution

Today the product is **source-first**: clone repo, install Python deps, run `python -m acbatch`.
There is no published PyPI wheel or signed Windows installer in this repository.

## Current install model

```powershell
git clone https://github.com/RenNew1/AutoCADBatchTaskGenerator.git
cd AutoCADBatchTaskGenerator
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt   # optional openpyxl
python -m acbatch doctor
```

LISP (`script/`), SCR templates (`scr/`), and `config/` must stay adjacent to the package — paths are resolved from repo layout.

## Editable install (developers)

```powershell
pip install -e ".[dev]"
python -m acbatch list
pytest
```

See [pyproject.toml](../pyproject.toml).

## Windows installer (maintained scripts)

From repo root (requires Python 3.9+ on the **build** machine):

```powershell
.\installer\build_installer.ps1
```

Outputs:

| Artifact | Path |
|----------|------|
| Portable folder | `dist/AutoCADBatchTaskGenerator/` (`AutoCADBatchGUI.exe`, `AutoCADBatchCLI.exe`, `config/`, `script/`, …) |
| Zip | `release/AutoCADBatchTaskGenerator-0.1.0-win64.zip` |
| Setup.exe | `release/AutoCADBatchTaskGenerator-0.1.0-Setup.exe` if **Inno Setup 6** is installed |

End users still need **AutoCAD with accoreconsole** installed locally; the installer ships only this orchestrator.

Frozen builds resolve paths via `acbatch.paths.get_project_root()` (directory containing the `.exe`).

### Manual smoke test after build

```powershell
dist\AutoCADBatchTaskGenerator\AutoCADBatchCLI.exe doctor
dist\AutoCADBatchTaskGenerator\AutoCADBatchGUI.exe
```

## Optional: pip package only for orchestrator

Publishing to an internal index is possible with `pyproject.toml`, but you must either:

- Ship `script/` and `config/` as package data, or
- Document `ACBATCH_HOME` env var (would require a small code change to resolve roots).

Until that exists, treat the **git repo** as the distribution unit.

## Versioning

Use [CHANGELOG.md](../CHANGELOG.md) and git tags (`v0.2.0`). No automatic version bump in code yet.