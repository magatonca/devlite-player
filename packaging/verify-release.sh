#!/bin/sh
set -eu

if [ "$#" -ne 2 ]; then
    echo "Uso: $0 <keyring-oficial.gpg> <diretorio-dos-artefatos>" >&2
    exit 2
fi

KEYRING=$1
ARTIFACT_DIR=$2
gpgv --keyring "$KEYRING" "$ARTIFACT_DIR/SHA256SUMS.sig" "$ARTIFACT_DIR/SHA256SUMS"
(cd "$ARTIFACT_DIR" && sha256sum -c SHA256SUMS)
