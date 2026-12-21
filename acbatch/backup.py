"""Source-file backup and output mirroring.

Backup rules (doc 4.2): automatically store a copy of the original file,
mirror the original directory hierarchy, and by default leave the source unchanged.
"""

from __future__ import annotations

import shutil
from pathlib import Path


def backup_source(source: Path, rel: Path, backup_dir: Path) -> Path:
    """Copy the source file to backup_dir, preserving the relative directory structure. Return the backup path."""
    dest = backup_dir / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, dest)
    return dest


def mirror_to_output(source: Path, rel: Path, output_dir: Path) -> Path:
    """Copy the source file to its location under output_dir (so in-place-modify modules work on a copy).

    Return the output copy's path. The original directory hierarchy is fully preserved.
    """
    dest = output_dir / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, dest)
    return dest


def output_path_for(rel: Path, output_dir: Path, new_suffix: str | None = None) -> Path:
    """Compute the output path for rel (optionally with a new suffix,
    e.g. .pdf / .dxf) and create its parent directory."""
    dest = output_dir / rel
    if new_suffix:
        dest = dest.with_suffix(new_suffix)
    dest.parent.mkdir(parents=True, exist_ok=True)
    return dest
