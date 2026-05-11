from __future__ import annotations

import json
import os
from dataclasses import dataclass, asdict
from pathlib import Path


@dataclass
class FileState:
    offset: int = 0
    inode: int = 0
    size: int = 0


class WatcherState:
    """Per-file byte-offset tracker.

    Handles rotation: if the file's inode changes or its size shrinks below the
    saved offset, we reset offset to 0 and re-read from the start.
    """

    def __init__(self, path: Path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._files: dict[str, FileState] = {}
        self._load()

    def _load(self) -> None:
        if not self.path.exists():
            return
        try:
            raw = json.loads(self.path.read_text())
        except (OSError, json.JSONDecodeError):
            return
        for k, v in (raw.get("files") or {}).items():
            self._files[k] = FileState(**v)

    def save(self) -> None:
        data = {"files": {k: asdict(v) for k, v in self._files.items()}}
        tmp = self.path.with_suffix(self.path.suffix + ".tmp")
        tmp.write_text(json.dumps(data, indent=2))
        os.replace(tmp, self.path)

    def read_new_text(self, history_path: Path) -> tuple[str, FileState]:
        """Return text appended since the last call, and the updated state.

        Returns ("", state) if the file hasn't grown.
        """
        key = str(history_path)
        prev = self._files.get(key, FileState())
        try:
            stat = history_path.stat()
        except FileNotFoundError:
            return "", prev

        # Detect rotation / truncation.
        offset = prev.offset
        if stat.st_ino != prev.inode or stat.st_size < prev.offset:
            offset = 0

        if stat.st_size == offset:
            new_state = FileState(offset=offset, inode=stat.st_ino, size=stat.st_size)
            self._files[key] = new_state
            return "", new_state

        with history_path.open("rb") as f:
            f.seek(offset)
            chunk = f.read(stat.st_size - offset)

        text = chunk.decode("utf-8", errors="replace")
        new_state = FileState(offset=stat.st_size, inode=stat.st_ino, size=stat.st_size)
        self._files[key] = new_state
        return text, new_state
