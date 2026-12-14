# Observabilité

| Outil | Adresse | Rôle |
|---|---|---|
| Grafana | http://localhost:3000 (compte `admin`, mot de passe `GRAFANA_ADMIN_PASSWORD`) | Tableau de bord « Market - observabilité » |
| Prometheus | http://localhost:9090 | Collecte les métriques toutes les 5 s, évalue les alertes (`/alerts`) |
| Jaeger | http://localhost:16686 | Traces OpenTelemetry |

## Métriques

Mêmes noms dans les 5 services (`/metrics`) : `http_requests_total{service, method, route, status}` et `http_request_duration_seconds`. En plus : `orders_total{status}` et `circuit_breaker_state{dependency}` (Commandes), `graphql_errors_total{code}` (Catalogue). Kong expose `kong_http_requests_total`, kafka-exporter les positions des topics, Spark `streaming_*` (débit, positions, latence, événements écartés).

`streaming_consumer_lag` = messages arrivés dans Kafka moins messages traités par Spark.

## Alertes (`prometheus/rules.yml`)

| Alerte | Condition |
|---|---|
| ServiceIndisponible | un composant ne répond plus |
| TauxErreurEleve | plus de 5 % d'erreurs 5xx pendant 15 s |
| ReponsesLentes | 95 % des réponses au-dessus de 1 s pendant 15 s |
| CircuitOuvert | un circuit breaker est ouvert |
| BrokerKafkaManquant | moins de 3 brokers en ligne |
| RetardKafkaEleve | plus de 1 000 messages de retard pendant 1 minute |

Un service est **dégradé** s'il ne répond plus, s'il renvoie trop d'erreurs ou s'il répond trop lentement.

## Traces et logs

Chaque service envoie ses traces à Jaeger. Les logs sont en JSON, une ligne par événement, avec le `trace_id` : on passe d'une ligne de log à la trace complète de la requête.

## Tableau de bord

`grafana/build_dashboard.py` génère `grafana/dashboards/market.json` : modifier le script puis le relancer.

Il n'y a pas de collecteur OpenTelemetry séparé : les services envoient directement à Jaeger.
