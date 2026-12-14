#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export MSYS_NO_PATHCONV=1

bench=market_bench
out=docs/dossier-technique/explain
mkdir -p "$out"

psql_bench() {
    docker compose exec -T postgres sh -c "psql -U \"\$POSTGRES_USER\" -d $bench -v ON_ERROR_STOP=1 -q"
}

migrate() {
    POSTGRES_DB=$bench docker compose run --rm --no-deps orders-migrate alembic -c alembic/alembic.ini upgrade "$1"
}

docker compose exec -T postgres sh -c "dropdb -U \"\$POSTGRES_USER\" --if-exists $bench && createdb -U \"\$POSTGRES_USER\" $bench"

migrate 0006
echo "Création d'un million de commandes..."
psql_bench < scripts/bench/donnees.sql
psql_bench < scripts/bench/requetes.sql > "$out/1-sans-index.txt"

migrate 0007
echo "VACUUM ANALYZE;" | psql_bench
psql_bench < scripts/bench/requetes.sql > "$out/2-avec-index.txt"

migrate 0008
echo "VACUUM ANALYZE;" | psql_bench
psql_bench < scripts/bench/requetes.sql > "$out/3-partitionnee.txt"

for file in "$out"/*.txt; do
    echo "== $file"
    grep -E "^=== |Execution Time" "$file"
done
