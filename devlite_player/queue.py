from __future__ import annotations

import random
from dataclasses import dataclass


@dataclass(frozen=True)
class QueueItem:
    media_id: int | None
    path: str
    title: str
    artist: str = ""


class PlaybackQueue:
    def __init__(self) -> None:
        self.items: list[QueueItem] = []
        self.index = -1
        self.shuffle = False
        self.repeat = "none"  # none, one, queue

    @property
    def current(self) -> QueueItem | None:
        return self.items[self.index] if 0 <= self.index < len(self.items) else None

    def replace(self, items: list[QueueItem], start: int = 0) -> QueueItem | None:
        self.items = list(items); self.index = min(max(start, 0), len(self.items) - 1) if self.items else -1
        return self.current

    def append(self, item: QueueItem) -> None:
        self.items.append(item)
        if self.index < 0: self.index = 0

    def next(self) -> QueueItem | None:
        if not self.items: return None
        if self.repeat == "one": return self.current
        if self.shuffle and len(self.items) > 1:
            choices = [i for i in range(len(self.items)) if i != self.index]
            self.index = random.choice(choices)
        else:
            self.index += 1
            if self.index >= len(self.items):
                if self.repeat == "queue": self.index = 0
                else: self.index = -1; return None
        return self.current

    def previous(self) -> QueueItem | None:
        if not self.items: return None
        self.index = (self.index - 1) % len(self.items)
        return self.current
