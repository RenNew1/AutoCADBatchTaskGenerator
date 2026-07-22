"""Resume-from-checkpoint state management (doc 4.2 resume mechanism).

Records successfully processed files using a fingerprint of
(module name + relative path + source file mtime+size); on a second run,
already-completed tasks are skipped automatically and only new / unprocessed /
changed drawings are processed. State files are stored per module at
log/.state/<module>.json.
"""
from __future__ import annotations

import json
from pathlib import Path


class ResumeState:
    def __init__(self, log_dir: Path, module: str):
        self.dir = log_dir / ".state"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.file = self.dir / f"{module}.json"
        self._done: dict[str, str] = {}
        if self.file.exists():
            try:
                self._done = json.loads(self.file.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                self._done = {}

    @staticmethod
    def fingerprint(source: Path) -> str:
        st = source.stat()
        return f"{int(st.st_mtime)}:{st.st_size}"

    def is_done(self, key: str, source: Path) -> bool:
        return self._done.get(key) == self.fingerprint(source)

    def mark_done(self, key: str, source: Path) -> None:
        self._done[key] = self.fingerprint(source)

    def save(self) -> None:
        self.file.write_text(
            json.dumps(self._done, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def clear(self) -> None:
        self._done = {}
        if self.file.exists():
            self.file.unlink()
