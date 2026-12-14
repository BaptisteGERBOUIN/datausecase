#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export MSYS_NO_PATHCONV=1

case "${1:-}" in
base)
    docker compose cp scripts/bench/lecture.sql postgres:/tmp/lecture.sql
    docker compose cp scripts/bench/ecriture.sql postgres:/tmp/ecriture.sql
    docker compose exec -T postgres sh -c 'pgbench -U "$POSTGRES_USER" -n -c 20 -j 4 -T 30 -r -f /tmp/lecture.sql@9 -f /tmp/ecriture.sql@1 market_bench'
    ;;
api)
    password=$(grep '^DEMO_USERS_PASSWORD=' .env | cut -d= -f2- | tr -d '\r"')
    token=$(printf '{"email":"admin@market.example","password":"%s"}' "$password" \
        | curl -sf -H 'Content-Type: application/json' --data-binary @- http://localhost:8000/v1/auth/login \
        | sed 's/.*"access_token":"\([^"]*\)".*/\1/')
    TOKEN="$token" docker run --rm -i --network market_default -e TOKEN grafana/k6:0.54.0 run --quiet - < scripts/bench/api.js
    ;;
*)
    echo "usage : scripts/charge.sh base|api  (base : lancer scripts/explain.sh avant)" >&2
    exit 2
    ;;
esac
