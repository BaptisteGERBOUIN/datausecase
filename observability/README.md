# Observabilité

| Dossier | Contenu |
|---|---|
| `prometheus/` | `prometheus.yml` (cibles : services, Kafka, Spark), règles d'alerte. |
| `grafana/` | Datasources et dashboards provisionnés (santé des services, latence p95/p99, lag Kafka, msg/s, erreurs). |
| `otel/` | Configuration du collecteur OpenTelemetry (traces entre services, utile pour suivre une Saga). |
