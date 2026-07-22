# Five-minute quick start

Assumes **Windows**, **AutoCAD 2014+** with `accoreconsole.exe`, and **Python 3.9+**.

## 1. Clone and optional Excel support

```powershell
cd AutoCADBatchTaskGenerator
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

`openpyxl` is optional; module m08 falls back to CSV without it.

## 2. Environment check

```powershell
python -m acbatch doctor
```

Fix `accoreconsole_path` in `config/settings.json` if auto-detect fails.

## 3. Add one drawing

Copy a test DWG into `input/` (keep customer data out of git).

## 4. Dry run (no CAD work)

```powershell
python -m acbatch run m08 --dry-run
```

You should see pending files listed in `log/`.

## 5. Real run (read-only extraction)

```powershell
python -m acbatch run m08 --set input_dir=input --set max_workers=1
```

Check:

- `output/` — per-drawing `.acbdata` files
- `output/_reports/` — aggregated CSV or Excel
- `log/` — `m08_*.report.json` and `log/lisp/m08/`

## 6. GUI

Double-click `启动界面.pyw` or:

```powershell
python -m acbatch gui
```

Pick input/output/backup folders each run; see [HELP.md](../HELP.md).

## Next steps

- [CONFIG_GUIDE.md](CONFIG_GUIDE.md) — tune module JSON files
- [TESTING.md](TESTING.md) — automated tests + manual acceptance
- [CASE_STUDY.md](CASE_STUDY.md) — why the architecture looks like this