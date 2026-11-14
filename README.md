# Market — plateforme data (projet final EFREI)

Plateforme data end-to-end pour Market, un e-commerce fictif d'accessoires high-tech : microservices FastAPI, PostgreSQL + MongoDB, Kafka + Spark (streaming et batch), Data Lake MinIO, front Dash.

Plan détaillé de l'architecture : [docs/architecture/architecture.md](docs/architecture/architecture.md).

## Arborescence

| Dossier / fichier | Rôle |
|---|---|
| `contracts/` | Contrats écrits d'abord (contract-first) : OpenAPI, GraphQL, événements Kafka |
| `services/` | Un dossier par microservice : `orders`, `stock`, `payment`, `catalog`, `auth` |
| `data/` | PostgreSQL partagé, Kafka, générateur de trafic, Spark Streaming, Lakehouse (batch), API Dashboard |
| `gateway/` | Configuration de Kong, Traefik ou NGINX |
| `observability/` | Prometheus, Grafana, OpenTelemetry |
| `docs/` | ADR, schémas d'architecture, dossier technique |
| `ci/` | Intégration continue : les tests se lancent à chaque commit |
| `ui/` | Application Market (Dash, 5 onglets) : appelle seulement la gateway |
| `docker-compose.yml` | Démarre toute la plateforme avec une seule commande *(à écrire)* |
| `.env.example` | Variables à remplir. Le vrai `.env` reste hors du dépôt |

Chaque dossier a son propre `README.md`.

## Lancer le projet

À venir : `docker compose up` démarrera tout l'environnement (copier `.env.example` en `.env` avant).

En attendant, un service seul :

```bash
cd services/orders-service
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8001   # http://localhost:8001/health
pytest
```
