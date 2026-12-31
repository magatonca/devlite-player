#!/bin/sh
set -eu
rm -f "$HOME/.local/bin/devlite-player" "$HOME/.local/share/applications/devlite-player.desktop" "$HOME/.local/share/icons/hicolor/scalable/apps/devlite-player.svg"
echo "DevLite Player removido; dados em ~/.config/devlite-player e ~/.local/share/devlite-player foram preservados."
