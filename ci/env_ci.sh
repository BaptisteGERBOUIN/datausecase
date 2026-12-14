#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

target="${1:-.env}"
if [ -e "$target" ]; then
    echo "$target existe déjà : rien n'est écrasé" >&2
    exit 1
fi

while IFS= read -r line; do
    line="${line%$'\r'}"
    if [[ "$line" == *=CHANGE_ME ]]; then
        line="${line%CHANGE_ME}$(openssl rand -hex 24)"
    fi
    printf '%s\n' "$line"
done < .env.example > "$target"
