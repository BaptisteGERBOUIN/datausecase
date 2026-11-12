# Market — plateforme data (projet final EFREI)

Plateforme data end-to-end pour Market, un e-commerce fictif : microservices FastAPI, PostgreSQL + MongoDB, Kafka + Spark, Data Lake MinIO, front Dash.

## Arborescence

| Dossier | Contenu |
|---|---|
| `frontend/` | Application Dash (vue d'ensemble, commandes, catalogue, logistique, observabilité) |
| `backend/` | Un dossier par microservice FastAPI : `orders`, `inventory`, `payments`, `catalog`, `auth` |
| `database/postgres/` | Scripts SQL `01_orders.sql` … `05_roles.sql`, `99_reset_dev.sql` — voir [README](database/postgres/README.md) |
| `database/mongo/` | Collection `catalog` et données de démo |
| `data-platform/streaming/` | Kafka + Spark Structured Streaming |
| `data-platform/lakehouse/` | Pipelines batch raw → staging → curated → consumption |
| `infrastructure/` | Gateway, Prometheus/Grafana, MinIO, config Docker |
| `tests/` | Tests d'intégration et scénarios multi-composants |
| `docs/adr/` | Décisions d'architecture (ADR-001, ADR-002…) |
| `docs/architecture/` | Schémas, matrice des droits, procédure d'installation |

## Lancer le projet

À venir : `docker compose up` démarrera tout l'environnement (copier `.env.example` en `.env` avant).
