#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export MSYS_NO_PATHCONV=1

src="${1:?usage : scripts/restauration.sh sauvegardes/<dossier>}"
copy=market_restauration

docker compose exec -T postgres sh -c "dropdb -U \"\$POSTGRES_USER\" --if-exists $copy && createdb -U \"\$POSTGRES_USER\" $copy"
docker compose exec -T postgres sh -c "pg_restore -U \"\$POSTGRES_USER\" -d $copy --exit-on-error" < "$src/postgres.dump"
docker compose exec -T mongo sh -c "mongorestore --quiet -u \"\$MONGO_INITDB_ROOT_USERNAME\" -p \"\$MONGO_INITDB_ROOT_PASSWORD\" --authenticationDatabase admin --archive --gzip --drop --nsFrom 'market.*' --nsTo '$copy.*'" < "$src/mongo.archive.gz"

count_sql() {
    docker compose exec -T postgres sh -c "psql -U \"\$POSTGRES_USER\" -d $1 -At -F ' ' -c \"
        SELECT 'auth.users', count(*) FROM auth.users
        UNION ALL SELECT 'orders.customers', count(*) FROM orders.customers
        UNION ALL SELECT 'orders.orders', count(*) FROM orders.orders
        UNION ALL SELECT 'orders.order_items', count(*) FROM orders.order_items
        UNION ALL SELECT 'inventory.stock', count(*) FROM inventory.stock
        UNION ALL SELECT 'payments.payments', count(*) FROM payments.payments\""
}

count_products() {
    docker compose exec -T mongo sh -c "mongosh --quiet -u \"\$MONGO_INITDB_ROOT_USERNAME\" -p \"\$MONGO_INITDB_ROOT_PASSWORD\" --authenticationDatabase admin --eval \"print('mongo.catalog ' + db.getSiblingDB('$1').catalog.countDocuments())\""
}

source_db=$(docker compose exec -T postgres sh -c 'printf %s "$POSTGRES_DB"')
original="$(count_sql "$source_db"; count_products market)"
restored="$(count_sql "$copy"; count_products "$copy")"

echo "--- source ---"
echo "$original"
echo "--- restaurée ---"
echo "$restored"

if [ "$original" = "$restored" ]; then
    echo "Restauration vérifiée : mêmes nombres de lignes."
else
    echo "Écart entre la source et la copie (des écritures ont pu arriver après la sauvegarde)." >&2
    exit 1
fi
