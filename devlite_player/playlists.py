from __future__ import annotations

from pathlib import Path


def import_m3u(path: Path) -> list[Path]:
    items: list[Path] = []
    for line in path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            items.append((path.parent / line).resolve() if not Path(line).is_absolute() else Path(line))
    return items


def export_m3u(path: Path, items: list[str]) -> None:
    path.write_text("#EXTM3U\n" + "\n".join(items) + "\n", encoding="utf-8")
