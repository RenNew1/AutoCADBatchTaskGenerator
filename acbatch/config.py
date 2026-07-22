"""Configuration loading and merging.

Configuration source priority (lowest to highest):
  built-in defaults -> config/settings.json -> command-line --set overrides.

Module-specific configuration (plot styles / layer standards / field mapping /
pipeline) is stored separately under config/ and read by each module on demand;
this file only handles global run parameters.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any

from .paths import get_data_root, get_project_root, get_resource_root

RESOURCE_ROOT = get_resource_root()
DATA_ROOT = get_data_root()
# Alias used by GUI / docs (bundled assets)
PROJECT_ROOT = RESOURCE_ROOT


DEFAULTS: dict[str, Any] = {
    # Absolute path to accoreconsole.exe. Leave empty to auto-probe common install locations.
    "accoreconsole_path": "",
    # Directory containing DWG files to process (relative to project root or absolute)
    "input_dir": "input",
    # Output directory: processed DWG / PDF / Excel
    "output_dir": "output",
    # Backup directory for original files
    "backup_dir": "backup",
    # Log directory
    "log_dir": "log",
    # Whether to recurse into subdirectories (all nested folders)
    "recursive": True,
    # Whether to back up original files before processing
    "backup_enabled": True,
    # Whether to overwrite source files (default False: source is untouched, results go to output)
    "overwrite_source": False,
    # Per-file processing timeout (seconds); on timeout the file is treated as failed and skipped
    "timeout_seconds": 600,
    # Number of concurrent processes (each accoreconsole is a separate process). 1 = serial
    "max_workers": 1,
    # Resume from checkpoint: skip files already processed successfully
    "resume": True,
    # Hard version requirement: accoreconsole older than this version is refused (see doc 4.1)
    "min_acad_version": 2014,
    # /product passed to accoreconsole (ACAD / ACADLT etc.); usually left empty
    "product": "",
    # Language /l; leave empty to use the default
    "language": "",
    # Encoding of generated .scr files. When they contain non-ASCII layer names / replacement
    # text and AutoCAD reads garbled characters, on Chinese Windows you can switch to "mbcs"
    # (the system GBK code page) to match what accoreconsole expects.
    "script_encoding": "utf-8",
}


@dataclass
class Config:
    accoreconsole_path: str = ""
    input_dir: str = "input"
    output_dir: str = "output"
    backup_dir: str = "backup"
    log_dir: str = "log"
    recursive: bool = True
    backup_enabled: bool = True
    overwrite_source: bool = False
    timeout_seconds: int = 600
    max_workers: int = 1
    resume: bool = True
    min_acad_version: int = 2014
    product: str = ""
    language: str = ""
    script_encoding: str = "utf-8"
    # Directory of the config file, so modules can read sibling configs
    config_dir: Path = field(default=RESOURCE_ROOT / "config")

    # --- Derived absolute paths ----------------------------------------
    def _abs(self, value: str) -> Path:
        p = Path(value)
        return p if p.is_absolute() else (DATA_ROOT / p)

    @property
    def input_path(self) -> Path:
        return self._abs(self.input_dir)

    @property
    def output_path(self) -> Path:
        return self._abs(self.output_dir)

    @property
    def backup_path(self) -> Path:
        return self._abs(self.backup_dir)

    @property
    def log_path(self) -> Path:
        return self._abs(self.log_dir)

    @property
    def script_dir(self) -> Path:
        return RESOURCE_ROOT / "script"

    @property
    def scr_dir(self) -> Path:
        return RESOURCE_ROOT / "scr"

    def module_config(self, name: str) -> dict[str, Any]:
        """Read module-specific config config/<name>.json; return empty dict if missing."""
        path = self.config_dir / f"{name}.json"
        if not path.exists():
            return {}
        return json.loads(path.read_text(encoding="utf-8"))

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d.pop("config_dir", None)
        return d


def _coerce(defaults: dict[str, Any], key: str, value: Any) -> Any:
    """Coerce a string override to the type of its default value (used by --set key=value)."""
    proto = defaults.get(key)
    if isinstance(proto, bool):
        if isinstance(value, str):
            return value.strip().lower() in ("1", "true", "yes", "y", "on")
        return bool(value)
    if isinstance(proto, int) and not isinstance(proto, bool):
        return int(value)
    return value


def load_config(
    config_file: str | Path | None = None,
    overrides: dict[str, Any] | None = None,
) -> Config:
    """Load configuration.

    config_file: path to settings.json; if None, use config/settings.json.
    overrides:   command-line overrides (already parsed into a dict).
    """
    data = dict(DEFAULTS)

    if config_file is None:
        config_file = RESOURCE_ROOT / "config" / "settings.json"
    config_file = Path(config_file)

    if config_file.exists():
        file_data = json.loads(config_file.read_text(encoding="utf-8"))
        for k, v in file_data.items():
            if k in data:
                data[k] = v

    if overrides:
        for k, v in overrides.items():
            if k in data:
                data[k] = _coerce(DEFAULTS, k, v)

    cfg = Config(**data)
    cfg.config_dir = config_file.parent
    return cfg
