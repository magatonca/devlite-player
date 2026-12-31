from pathlib import Path

from devlite_player.database import Database
from devlite_player.library import Library
from devlite_player.metadata import media_kind
from devlite_player.playlists import export_m3u, import_m3u


def test_media_kind():
    assert media_kind(Path("x.MP3")) == "audio"
    assert media_kind(Path("x.mkv")) == "video"
    assert media_kind(Path("x.txt")) is None


def test_library_indexes_and_search(tmp_path):
    media = tmp_path / "music"; media.mkdir(); (media / "song.mp3").write_bytes(b"not-a-real-file")
    db = Database(tmp_path / "library.sqlite3")
    assert Library(db).scan([str(media)]) == 1
    assert db.search("song")[0]["title"] == "song"
    db.close()


def test_m3u_roundtrip(tmp_path):
    path = tmp_path / "list.m3u8"
    export_m3u(path, ["/tmp/a.mp3", "/tmp/b.mp4"])
    assert import_m3u(path) == [Path("/tmp/a.mp3"), Path("/tmp/b.mp4")]
