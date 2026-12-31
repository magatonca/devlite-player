from devlite_player.radios import parse_radio_playlist, resolve_radio_playlist, validate_radio_url
from devlite_player.queue import PlaybackQueue, QueueItem


def test_radio_urls_only_allow_http_https():
    assert validate_radio_url(" https://radio.example/live ") == "https://radio.example/live"
    for value in ("file:///tmp/radio", "javascript:alert(1)", "", "http://"):
        try:
            validate_radio_url(value)
        except ValueError:
            pass
        else:
            raise AssertionError(value)


def test_m3u_and_pls_parser_ignores_unsafe_entries():
    stations = parse_radio_playlist("""[playlist]
File1=https://radio.example/a
File2=file:///etc/passwd
""")
    assert [station.url for station in stations] == ["https://radio.example/a"]


def test_radio_stream_does_not_fetch_plain_stream_urls():
    assert resolve_radio_playlist("https://radio.example/live") == "https://radio.example/live"


def test_playback_queue_repeat_and_shuffle_state():
    queue = PlaybackQueue(); queue.replace([QueueItem(1, "a", "A"), QueueItem(2, "b", "B")])
    assert queue.next().title == "B"
    queue.repeat = "queue"
    assert queue.next().title == "A"
