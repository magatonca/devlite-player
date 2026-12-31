"""Acesso seguro a serviços oficiais; não implementa login nem reprodução protegida."""

from __future__ import annotations

import shutil
import subprocess
import webbrowser
from dataclasses import dataclass


@dataclass(frozen=True)
class StreamingService:
    name: str
    url: str
    desktop_commands: tuple[str, ...]


SERVICES = (
    StreamingService("Spotify", "https://open.spotify.com/", ("spotify",)),
    StreamingService("Deezer", "https://www.deezer.com/", ("deezer",)),
    StreamingService("YouTube Music", "https://music.youtube.com/", ("youtube-music",)),
)


def open_official_service(service: StreamingService) -> str:
    """Tenta o cliente oficial pelo PATH e cai para o navegador padrão.

    Nenhum argumento externo é interpretado como comando e não há armazenamento de credenciais.
    """
    for command in service.desktop_commands:
        executable = shutil.which(command)
        if executable:
            subprocess.Popen([executable], close_fds=True)  # noqa: S603 - caminho vem do PATH
            return "aplicativo"
    webbrowser.open(service.url)
    return "navegador"
