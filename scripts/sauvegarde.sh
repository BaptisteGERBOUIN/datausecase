#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export MSYS_NO_PATHCONV=1

dest="${1:-sauvegardes/$(date +%Y%m%d-%H%M%S)}"
mkdir -p "$dest"

docker compose exec -T postgres sh -c 'pg_dumpall -U "$POSTGRES_USER" --roles-only --no-role-passwords' > "$dest/roles.sql"
docker compose exec -T postgres sh -c 'pg_dump -U "$POSTGRES_USER" -Fc "$POSTGRES_DB"' > "$dest/postgres.dump"
docker compose exec -T mongo sh -c 'mongodump --quiet -u "$MONGO_INITDB_ROOT_USERNAME" -p "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin --db market --archive --gzip' > "$dest/mongo.archive.gz"

du -h "$dest"/*
echo "Sauvegarde terminée : $dest"
