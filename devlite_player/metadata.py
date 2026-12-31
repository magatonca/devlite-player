from __future__ import annotations

import json
import subprocess
from pathlib import Path

SUPPORTED_AUDIO = {".mp3", ".flac", ".wav", ".ogg", ".opus", ".m4a", ".aac"}
SUPPORTED_VIDEO = {".mp4", ".mkv", ".avi", ".webm", ".mov", ".mpeg", ".mpg"}


def media_kind(path: Path) -> str | None:
    suffix = path.suffix.lower()
    return "audio" if suffix in SUPPORTED_AUDIO else "video" if suffix in SUPPORTED_VIDEO else None


def read_metadata(path: Path) -> dict:
    kind = media_kind(path)
    result = {"path": str(path), "kind": kind or "unknown", "title": path.stem, "artist": "", "album": "", "genre": "", "duration": 0.0}
    if not kind:
        return result
    try:
        completed = subprocess.run(["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", "-show_streams", str(path)], check=False, capture_output=True, text=True, timeout=8)
        if completed.returncode:
            return result
        data = json.loads(completed.stdout)
        tags = (data.get("format") or {}).get("tags") or {}
        def tag(name: str) -> str:
            return str(tags.get(name) or tags.get(name.upper()) or "")
        result.update(title=tag("title") or path.stem, artist=tag("artist"), album=tag("album"), genre=tag("genre"))
        result["duration"] = float((data.get("format") or {}).get("duration") or 0)
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return result
