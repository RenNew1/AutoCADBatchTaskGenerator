"""Resolve application roots for development and frozen (PyInstaller) layouts."""

from __future__ import annotations

import sys
from pathlib import Path


def _app_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def get_resource_root() -> Path:
    """Read-only bundle: config/, script/, scr/, HELP.md, …"""
    if getattr(sys, "frozen", False):
        app_dir = _app_dir()
        internal = app_dir / "_internal"
        if (internal / "config").is_dir() and (internal / "script").is_dir():
            return internal
        return app_dir
    return Path(__file__).resolve().parent.parent


def get_data_root() -> Path:
    """Writable runtime tree: input/, output/, backup/, log/, user state."""
    if getattr(sys, "frozen", False):
        return _app_dir()
    return Path(__file__).resolve().parent.parent


def get_project_root() -> Path:
    """Backward-compatible alias for :func:`get_resource_root`."""
    return get_resource_root()
