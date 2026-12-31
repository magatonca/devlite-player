#!/bin/sh
set -eu
base="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
mkdir -p "$HOME/.local/bin" "$HOME/.local/share/applications" "$HOME/.local/share/icons/hicolor/scalable/apps"
ln -sf "$base/run.sh" "$HOME/.local/bin/devlite-player"
cp "$base/assets/devlite-player.svg" "$HOME/.local/share/icons/hicolor/scalable/apps/devlite-player.svg"
sed "s|@BASE@|$base|g" "$base/packaging/devlite-player.desktop.in" > "$HOME/.local/share/applications/devlite-player.desktop"
echo "DevLite Player instalado em ~/.local/bin/devlite-player"
