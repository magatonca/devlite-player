from __future__ import annotations

from dataclasses import dataclass
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.parse import urlparse

ALLOWED_SCHEMES = {"http", "https"}
MAX_PLAYLIST_BYTES = 512 * 1024


@dataclass(frozen=True)
class RadioStation:
    name: str
    url: str
    favorite: bool = False


def validate_radio_url(value: str) -> str:
    parsed = urlparse(value.strip())
    if parsed.scheme.lower() not in ALLOWED_SCHEMES or not parsed.netloc:
        raise ValueError("A rádio deve usar um endereço HTTP ou HTTPS válido.")
    if any(ch in value for ch in ("\x00", "\n", "\r")):
        raise ValueError("O endereço contém caracteres inválidos.")
    return value.strip()


def parse_radio_playlist(text: str) -> list[RadioStation]:
    """Lê URLs HTTP(S) de M3U/M3U8/PLS, ignorando entradas inválidas."""
    if len(text.encode("utf-8")) > MAX_PLAYLIST_BYTES:
        raise ValueError("A playlist de rádio excede o limite de 512 KiB.")
    result: list[RadioStation] = []
    pending_name = "Rádio online"
    lines = [line.strip() for line in text.splitlines()]
    for index, line in enumerate(lines):
        if line.startswith("#EXTINF:"):
            pending_name = line.split(",", 1)[-1].strip() or pending_name
            continue
        if line.upper().startswith("FILE") and "=" in line:
            line = line.split("=", 1)[1].strip()
        if not line or line.startswith("#") or line.startswith("["):
            continue
        try:
            url = validate_radio_url(line)
        except ValueError:
            continue
        result.append(RadioStation(pending_name if pending_name != "Rádio online" else f"Rádio {index + 1}", url))
        pending_name = "Rádio online"
    return result


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def resolve_radio_playlist(url: str, timeout: float = 5.0) -> str:
    """Resolve a small M3U/PLS over HTTP(S), refusing redirects and oversized bodies."""
    safe_url = validate_radio_url(url)
    if not safe_url.lower().split("?", 1)[0].endswith((".m3u", ".m3u8", ".pls")):
        return safe_url
    request = Request(safe_url, headers={"User-Agent": "DevLite-Player/1.0"})
    with build_opener(_NoRedirect()).open(request, timeout=timeout) as response:
        data = response.read(MAX_PLAYLIST_BYTES + 1)
    if len(data) > MAX_PLAYLIST_BYTES: raise ValueError("A playlist de rádio excede o limite de 512 KiB.")
    stations = parse_radio_playlist(data.decode("utf-8", errors="replace"))
    if not stations: raise ValueError("A playlist não contém uma URL HTTP(S) válida.")
    return stations[0].url
