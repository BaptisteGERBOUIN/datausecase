# Architecture du projet Market

## 1. Architecture globale du dépôt

Un seul dépôt pour toute la plateforme.

```
market/
├── contracts/            # Contrats écrits d'abord : OpenAPI, GraphQL, événements Kafka
├── services/             # Un dossier par microservice, chacun avec son langage
│   ├── orders-service/   # Commandes
│   ├── stock-service/    # Stock
│   ├── payment-service/  # Paiement
│   ├── catalog-service/  # Catalogue (MongoDB)
│   └── auth-service/     # Auth
├── data/                 # Kafka, Spark Streaming, Lakehouse, API Dashboard
├── gateway/              # Configuration de Kong, Traefik ou NGINX
├── observability/        # Prometheus, Grafana, OpenTelemetry
├── docs/                 # ADR, schémas de données, dossier technique
├── ci/                   # Intégration continue : les tests se lancent à chaque commit
├── ui/                   # Application Market (5 onglets) : appelle seulement la gateway
├── docker-compose.yml    # Démarre toute la plateforme avec une seule commande
├── .env.example          # Variables à remplir. Le vrai .env reste hors du dépôt
└── README.md             # Comment installer et lancer le projet
```

| Dossier / fichier | Rôle |
|---|---|
| `contracts/` | Contrats écrits d'abord (contract-first) : OpenAPI, GraphQL, événements Kafka |
| `services/` | Un dossier par microservice, chacun avec son langage |
| `data/` | Kafka, Spark Streaming, Lakehouse, API Dashboard |
| `gateway/` | Configuration de Kong, Traefik ou NGINX |
| `observability/` | Prometheus, Grafana, OpenTelemetry |
| `docs/` | ADR, schémas de données, dossier technique |
| `ci/` | Intégration continue : les tests se lancent à chaque commit |
| `ui/` | Application Market (5 onglets) : appelle seulement la gateway |
| `docker-compose.yml` | Démarre toute la plateforme avec une seule commande |
| `.env.example` | Variables à remplir. Le vrai `.env` reste hors du dépôt |
| `README.md` | Comment installer et lancer le projet |

### Les 5 microservices

| Service | Rôle |
|---|---|
| `orders-service/` | Commandes |
| `stock-service/` | Stock |
| `payment-service/` | Paiement |
| `catalog-service/` | Catalogue (MongoDB) |
| `auth-service/` | Auth |

---

## 2. Un service Python (FastAPI) : les dossiers

Les mêmes rôles que côté Java, avec d'autres noms. Exemple avec le service Commandes : chaque dossier a son équivalent Java.

```
orders-service/             # Un service = un dossier = un seul langage
├── requirements.txt        # Dépendances : FastAPI, SQLAlchemy, httpx, PyJWT
├── Dockerfile              # Construit l'image du service
├── .env.example            # Variables à remplir. Le vrai .env reste hors du dépôt
├── alembic/                # Migrations : création du schéma orders
├── app/                    # Tout le code Python du service
│   ├── main.py             # Point d'entrée : crée l'application FastAPI
│   ├── routers/            # Endpoints REST /v1/orders (le controller de Java)
│   ├── schemas/            # Entrées et sorties de l'API, en Pydantic (le dto de Java)
│   ├── services/           # Logique métier : créer la commande, Saga, idempotence
│   ├── clients/            # Appels à Catalogue, Stock, Paiement, avec résilience
│   ├── repositories/       # Accès à PostgreSQL, schéma orders
│   ├── models/             # Les tables SQLAlchemy (l'entity de Java)
│   ├── security/           # Vérifie le JWT et le rôle : 401 ou 403
│   ├── core/               # Configuration lue depuis .env, connexion base, logs
│   └── exceptions/         # Erreurs métier et format d'erreur commun
└── tests/                  # Tests pytest : service, endpoints, parcours complet
```

### Correspondance Python / Spring Boot

| Python | Spring Boot |
|---|---|
| `routers` | `controller` |
| `schemas` | `dto` |
| `services` | `service` |
| `clients` | `client` |
| `repositories` | `repository` |
| `models` | `entity` |

### Rôle de chaque dossier de `app/`

| Dossier | Rôle |
|---|---|
| `main.py` | Point d'entrée : crée l'application FastAPI |
| `routers/` | Endpoints REST `/v1/orders` |
| `schemas/` | Entrées et sorties de l'API, en Pydantic |
| `services/` | Logique métier : créer la commande, Saga, idempotence |
| `clients/` | Appels à Catalogue, Stock, Paiement, avec résilience |
| `repositories/` | Accès à PostgreSQL, schéma `orders` |
| `models/` | Les tables SQLAlchemy |
| `security/` | Vérifie le JWT et le rôle : 401 ou 403 |
| `core/` | Configuration lue depuis `.env`, connexion base, logs |
| `exceptions/` | Erreurs métier et format d'erreur commun |
