from __future__ import annotations

import json
from pathlib import Path

from .metadata import media_kind


KNOWN_CONFIGS = (
    Path("~/.config/devlite-downloader/settings.json").expanduser(),
    Path("~/.config/devlite/downloader.json").expanduser(),
)


def discover_download_folders(configs: tuple[Path, ...] = KNOWN_CONFIGS) -> list[Path]:
    """Lê configurações do Downloader somente; nunca escreve nem importa código dele."""
    found: set[Path] = set()
    for config in configs:
        try: data = json.loads(config.read_text(encoding="utf-8"))
        except (OSError, ValueError, TypeError): continue
        candidates = data.get("download_dir"), data.get("download_folder"), data.get("directory"), *(data.get("download_folders") or [])
        for value in candidates:
            if isinstance(value, str):
                path = Path(value).expanduser()
                if path.is_dir(): found.add(path.resolve())
    return sorted(found)


def scan_completed_files(folders: list[Path]) -> list[Path]:
    result: list[Path] = []
    for folder in folders:
        if folder.is_dir():
            result.extend(path for path in folder.rglob("*") if path.is_file() and media_kind(path))
    return result
