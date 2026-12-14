# Spark Structured Streaming

Le job lit `orders.events`, `payments.events`, `stock.events` et `logistics.movements`, par micro-lots de 5 secondes, et écrit :

| Résultat | Topic | Règle |
|---|---|---|
| Commandes par minute glissante (pas de 10 s) | `metrics.orders` | créées, payées, annulées, chiffre d'affaires |
| Suspicion de fraude | `alerts` | 5 paiements refusés ou plus d'un même client en 1 minute |
| Rupture proche | `alerts` | stock d'un produit à 3 unités ou moins |
| Entrepôt plein | `alerts` | remplissage au-dessus de 90 % |

Filigrane : 2 minutes. Les événements sont dédoublonnés par `event_id`. Les checkpoints sont dans le volume `spark_checkpoints`.

Les seuils se règlent dans `docker-compose.yml` (`WATERMARK`, `FRAUD_THRESHOLD`, `STOCK_THRESHOLD`, `FILL_THRESHOLD`).

```
docker compose up -d spark-streaming
docker compose logs -f spark-streaming
docker compose run --rm --no-deps generator --mode rush --duration 30
docker compose exec kafka-1 /opt/kafka/bin/kafka-console-consumer.sh --bootstrap-server localhost:19092 --topic alerts --from-beginning
```

Tests (dans le conteneur, Java n'est pas nécessaire sur le PC) :

```
docker compose run --rm --no-deps --entrypoint python3 spark-streaming -m pytest -q
```

Pour repartir de zéro : arrêter le job, supprimer le volume `market_spark_checkpoints` et les topics, relancer `kafka-init`.
