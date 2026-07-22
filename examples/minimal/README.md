# Minimal configuration examples

Copy snippets into `config/settings.json` or pass the same keys via CLI:

```powershell
python -m acbatch run m08 --set input_dir=D:/drawings --set max_workers=2 --set timeout_seconds=300
```

See [settings-snippet.json](settings-snippet.json) for a documented override block.

Module business rules stay in `config/<module>.json` — see [docs/CONFIG_GUIDE.md](../../docs/CONFIG_GUIDE.md).