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
| `docker-compose.yml` | Démarre toute la plateforme avec une seule commande |
| `.env.example` | Variables à remplir. Le vrai `.env` reste hors du dépôt |

Chaque dossier a son propre `README.md`.

## Lancer le projet

Prérequis : Docker Desktop lancé. Commandes à taper dans PowerShell, à la racine du dépôt.

```powershell
Copy-Item .env.example .env        # puis remplacer chaque CHANGE_ME dans .env
docker compose up -d --build       # construit les images et démarre tout
docker compose ps -a               # vérifier l'état
```

Résultat attendu dans `docker compose ps -a` :

| Conteneur | État attendu | Rôle |
|---|---|---|
| `postgres`, `mongo` | `Up (healthy)` | Bases de données |
| `orders-migrate`, `stock-migrate`, `payment-migrate`, `auth-migrate` | `Exited (0)` | Créent le schéma et le rôle SQL de leur service (Alembic), puis s'arrêtent |
| `orders-service` … `auth-service` | `Up (healthy)` | Les 5 microservices : http://localhost:8001/health à 8005, Swagger sur `/docs` |

`Exited (0)` est normal pour les jobs : 0 veut dire « terminé sans erreur ». Un autre code → `docker compose logs <conteneur>`.

| Besoin | Commande |
|---|---|
| Lire les logs d'un conteneur | `docker compose logs -f <service>` |
| Arrêter (les données restent) | `docker compose down` |
| Repartir de zéro (**efface les bases**) | `docker compose down -v` |

Erreurs fréquentes :
- `port is already allocated` sur 5432 : un PostgreSQL Windows tourne déjà. Ajouter `POSTGRES_PORT=5433` dans `.env` (idem `MONGO_PORT` pour 27017).
- Mot de passe changé dans `.env` mais refusé : les bases ne lisent leurs comptes qu'au premier démarrage. `docker compose down -v` puis `up`.
- Mots de passe : éviter `@ / : # %` (ils sont insérés dans des URL de connexion).

Un service seul, sans Docker (développement) :

```bash
cd services/orders-service
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8001   # http://localhost:8001/health
pytest
```
