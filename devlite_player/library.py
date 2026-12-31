from __future__ import annotations

from pathlib import Path
from typing import Callable, Iterable

from .database import Database
from .metadata import media_kind, read_metadata


class Library:
    def __init__(self, database: Database) -> None:
        self.database = database

    def scan(self, folders: Iterable[str], progress: Callable[[int], None] | None = None) -> int:
        found: list[str] = []
        added = 0
        for folder in folders:
            root = Path(folder).expanduser()
            if not root.is_dir():
                continue
            for path in root.rglob("*"):
                if path.is_file() and media_kind(path):
                    resolved = str(path.resolve())
                    found.append(resolved)
                    self.database.upsert_media(read_metadata(Path(resolved)))
                    added += 1
                    if progress:
                        progress(added)
        self.database.remove_missing(found)
        return added
