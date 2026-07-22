"""Traversal of drawing files to process.

By default, recurse into the target folder and all subfolders (doc 4.2 file
traversal rules), preserving the original directory hierarchy (mirrored on output).
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


DWG_EXT = {".dwg"}
DXF_EXT = {".dxf"}


@dataclass
class Job:
    """A single drawing-processing task."""
    source: Path          # Absolute path to the source file
    rel: Path             # Path relative to input_dir (includes subdirs, used for mirrored output)

    @property
    def key(self) -> str:
        return str(self.rel).replace("\\", "/")


def discover(
    input_dir: Path,
    recursive: bool = True,
    exts: set[str] | None = None,
) -> list[Job]:
    """Traverse input_dir and return a task list sorted by relative path."""
    exts = {e.lower() for e in (exts or DWG_EXT)}
    if not input_dir.exists():
        raise FileNotFoundError(f"Input directory does not exist: {input_dir}")

    globber = input_dir.rglob("*") if recursive else input_dir.glob("*")
    jobs: list[Job] = []
    for p in globber:
        if p.is_file() and p.suffix.lower() in exts:
            jobs.append(Job(source=p.resolve(), rel=p.resolve().relative_to(input_dir.resolve())))

    jobs.sort(key=lambda j: j.key.lower())
    return jobs
