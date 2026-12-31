#!/bin/sh
set -eu

KEY_FINGERPRINT=34127380FADF4A7565561E4BF9729F210F80C94A
CHECKSUM_FILE=${1:-SHA256SUMS}
[ -f "$CHECKSUM_FILE" ] || { echo "Manifesto não encontrado: $CHECKSUM_FILE" >&2; exit 1; }

gpg --list-secret-keys --with-colons "$KEY_FINGERPRINT" | grep -q '^sec:' || {
    echo "Chave oficial DevLite OS Release não encontrada: $KEY_FINGERPRINT" >&2
    exit 1
}

OUTPUT=$(dirname -- "$CHECKSUM_FILE")/SHA256SUMS.sig
exec gpg --batch --local-user "$KEY_FINGERPRINT" --output "$OUTPUT" --detach-sign "$CHECKSUM_FILE"
