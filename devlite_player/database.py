from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Iterable


SCHEMA = """
CREATE TABLE IF NOT EXISTS media (
 id INTEGER PRIMARY KEY, path TEXT NOT NULL UNIQUE, kind TEXT NOT NULL,
 title TEXT NOT NULL, artist TEXT NOT NULL DEFAULT '', album TEXT NOT NULL DEFAULT '',
 genre TEXT NOT NULL DEFAULT '', duration REAL NOT NULL DEFAULT 0, favorite INTEGER NOT NULL DEFAULT 0,
 added_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, played_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_media_search ON media(title, artist, album);
CREATE TABLE IF NOT EXISTS playlists (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE);
CREATE TABLE IF NOT EXISTS playlist_items (playlist_id INTEGER NOT NULL, media_id INTEGER NOT NULL,
 position INTEGER NOT NULL, PRIMARY KEY (playlist_id, position),
 FOREIGN KEY(playlist_id) REFERENCES playlists(id) ON DELETE CASCADE,
 FOREIGN KEY(media_id) REFERENCES media(id) ON DELETE CASCADE);
CREATE TABLE IF NOT EXISTS radio_stations (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL, url TEXT NOT NULL UNIQUE, favorite INTEGER NOT NULL DEFAULT 0);
"""


class Database:
    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys=ON")
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()

    def upsert_media(self, item: dict) -> int:
        columns = ("path", "kind", "title", "artist", "album", "genre", "duration")
        values = tuple(item.get(c, "" if c != "duration" else 0) for c in columns)
        self.conn.execute(
            "INSERT INTO media(path,kind,title,artist,album,genre,duration) VALUES(?,?,?,?,?,?,?) "
            "ON CONFLICT(path) DO UPDATE SET kind=excluded.kind,title=excluded.title,artist=excluded.artist,"
            "album=excluded.album,genre=excluded.genre,duration=excluded.duration", values)
        self.conn.commit()
        return int(self.conn.execute("SELECT id FROM media WHERE path=?", (item["path"],)).fetchone()[0])

    def remove_missing(self, paths: Iterable[str]) -> int:
        known = set(paths)
        rows = self.conn.execute("SELECT path FROM media").fetchall()
        gone = [r[0] for r in rows if r[0] not in known]
        self.conn.executemany("DELETE FROM media WHERE path=?", ((p,) for p in gone))
        self.conn.commit()
        return len(gone)

    def search(self, query: str = "", kind: str | None = None) -> list[sqlite3.Row]:
        pattern = f"%{query}%"
        if kind:
            return list(self.conn.execute("SELECT * FROM media WHERE kind=? AND (title LIKE ? OR artist LIKE ? OR album LIKE ?) ORDER BY title COLLATE NOCASE", (kind, pattern, pattern, pattern)))
        return list(self.conn.execute("SELECT * FROM media WHERE title LIKE ? OR artist LIKE ? OR album LIKE ? ORDER BY title COLLATE NOCASE", (pattern, pattern, pattern)))

    def set_favorite(self, media_id: int, value: bool) -> None:
        self.conn.execute("UPDATE media SET favorite=? WHERE id=?", (int(value), media_id))
        self.conn.commit()

    def mark_played(self, media_id: int) -> None:
        self.conn.execute("UPDATE media SET played_at=CURRENT_TIMESTAMP WHERE id=?", (media_id,))
        self.conn.commit()

    def counts(self) -> dict[str, int]:
        return {r[0]: r[1] for r in self.conn.execute("SELECT kind, COUNT(*) FROM media GROUP BY kind")}

    def list_media(self, kind: str | None = None, favorites: bool = False) -> list[sqlite3.Row]:
        clauses, values = [], []
        if kind: clauses.append("kind=?"); values.append(kind)
        if favorites: clauses.append("favorite=1")
        where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        return list(self.conn.execute(f"SELECT * FROM media{where} ORDER BY title COLLATE NOCASE", values))

    def artists(self) -> list[sqlite3.Row]:
        return list(self.conn.execute("SELECT artist, COUNT(*) AS total FROM media WHERE artist<>'' GROUP BY artist ORDER BY artist COLLATE NOCASE"))

    def albums(self) -> list[sqlite3.Row]:
        return list(self.conn.execute("SELECT album, artist, COUNT(*) AS total FROM media WHERE album<>'' GROUP BY album, artist ORDER BY album COLLATE NOCASE"))

    def create_playlist(self, name: str) -> int:
        self.conn.execute("INSERT OR IGNORE INTO playlists(name) VALUES(?)", (name,)); self.conn.commit()
        return int(self.conn.execute("SELECT id FROM playlists WHERE name=?", (name,)).fetchone()[0])

    def playlists(self) -> list[sqlite3.Row]:
        return list(self.conn.execute("SELECT id, name FROM playlists ORDER BY name COLLATE NOCASE"))

    def add_to_playlist(self, playlist_id: int, media_id: int) -> None:
        position = self.conn.execute("SELECT COALESCE(MAX(position), -1)+1 FROM playlist_items WHERE playlist_id=?", (playlist_id,)).fetchone()[0]
        self.conn.execute("INSERT INTO playlist_items VALUES(?,?,?)", (playlist_id, media_id, position)); self.conn.commit()

    def list_radios(self) -> list[sqlite3.Row]:
        return list(self.conn.execute("SELECT * FROM radio_stations ORDER BY favorite DESC, name COLLATE NOCASE"))

    def save_radio(self, name: str, url: str, favorite: bool = False) -> None:
        self.conn.execute("INSERT INTO radio_stations(name,url,favorite) VALUES(?,?,?) ON CONFLICT(url) DO UPDATE SET name=excluded.name, favorite=excluded.favorite", (name.strip() or "Rádio online", url, int(favorite)))
        self.conn.commit()

    def toggle_radio_favorite(self, radio_id: int) -> None:
        self.conn.execute("UPDATE radio_stations SET favorite=1-favorite WHERE id=?", (radio_id,))
        self.conn.commit()
