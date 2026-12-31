from __future__ import annotations

import json
import os
from dataclasses import dataclass, asdict
from pathlib import Path


def _xdg(name: str, fallback: str) -> Path:
    return Path(os.environ.get(name, Path.home() / fallback)).expanduser()


CONFIG_DIR = _xdg("XDG_CONFIG_HOME", ".config") / "devlite-player"
DATA_DIR = _xdg("XDG_DATA_HOME", ".local/share") / "devlite-player"
CACHE_DIR = _xdg("XDG_CACHE_HOME", ".cache") / "devlite-player"


@dataclass
class Settings:
    theme: str = "auto"
    volume: float = 0.8
    folders: list[str] | None = None
    downloader_folders: list[str] | None = None

    def __post_init__(self) -> None:
        self.folders = self.folders or []
        self.downloader_folders = self.downloader_folders or []


def load_settings() -> Settings:
    path = CONFIG_DIR / "settings.json"
    try:
        return Settings(**json.loads(path.read_text(encoding="utf-8")))
    except (OSError, ValueError, TypeError):
        return Settings()


def save_settings(settings: Settings) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    temp = CONFIG_DIR / "settings.json.tmp"
    temp.write_text(json.dumps(asdict(settings), indent=2, ensure_ascii=False), encoding="utf-8")
    temp.replace(CONFIG_DIR / "settings.json")
