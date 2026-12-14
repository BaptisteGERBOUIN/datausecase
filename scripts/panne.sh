#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

gateway=http://localhost:8000
password=$(grep '^DEMO_USERS_PASSWORD=' .env | cut -d= -f2- | tr -d '\r"')
token=$(printf '{"email":"client@market.example","password":"%s"}' "$password" \
    | curl -sf -H 'Content-Type: application/json' --data-binary @- "$gateway/v1/auth/login" \
    | sed 's/.*"access_token":"\([^"]*\)".*/\1/')

trap 'docker compose start orders-service >/dev/null 2>&1' EXIT
ok=0
failed=0
start=$(date +%s)
killed=no
restarted=no
number=0

while [ $(($(date +%s) - start)) -lt 60 ]; do
    elapsed=$(($(date +%s) - start))
    if [ "$killed" = no ] && [ "$elapsed" -ge 20 ]; then
        echo "t=${elapsed}s : arrêt brutal de orders-service (le second exemplaire reste)"
        docker compose kill orders-service >/dev/null 2>&1 &
        killed=yes
    fi
    if [ "$restarted" = no ] && [ "$elapsed" -ge 45 ]; then
        echo "t=${elapsed}s : redémarrage de orders-service"
        docker compose start orders-service >/dev/null 2>&1 &
        restarted=yes
    fi
    number=$((number + 1))
    if [ $((number % 10)) -eq 0 ]; then
        code=$(curl -s -o /dev/null -m 5 -w '%{http_code}' -H "Authorization: Bearer $token" \
            -H "Idempotency-Key: panne-$start-$number" -H 'Content-Type: application/json' \
            -d '{"items":[{"product_id":3,"quantity":1}]}' "$gateway/v1/orders" || true)
    else
        code=$(curl -s -o /dev/null -m 5 -w '%{http_code}' -H "Authorization: Bearer $token" \
            "$gateway/v1/orders?limit=5" || true)
    fi
    case "$code" in
    200 | 201) ok=$((ok + 1)) ;;
    *)
        failed=$((failed + 1))
        echo "t=${elapsed}s : réponse $code"
        ;;
    esac
    sleep 0.8
done

wait
echo "$ok réponses correctes, $failed en échec"
