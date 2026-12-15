# Fiche de connexion

Les mots de passe ne sont **jamais** dans le dépôt : ils sont dans le fichier `.env` à la racine (non versionné). Cette fiche indique pour chaque accès l'adresse et la variable de `.env` qui contient le mot de passe.

Démarrage : `docker compose up -d`.

## Application et passerelle

| Quoi | Adresse | Compte |
|---|---|---|
| Interface Market (Dash) | http://localhost:8050 | comptes de démonstration ci-dessous |
| Passerelle Kong (point d'entrée des API) | http://localhost:8000 | jeton obtenu par `POST /v1/auth/login` |

### Comptes de démonstration de l'interface

Tous ont le même mot de passe : la valeur de `DEMO_USERS_PASSWORD`.

| Email | Rôle | Ce qu'il voit |
|---|---|---|
| `admin@market.example` | admin | tout |
| `camille.catalogue@market.example` | catalog_manager | catalogue (trois onglets) |
| `lea.analyste@market.example` | analyst | analyses |
| `louis.logistique@market.example` | logistics | logistique et alertes |
| `client@market.example` | customer | boutique et « Mes commandes » |

On peut aussi créer un compte client par l'inscription de la boutique.

## Observabilité et lac de données

| Quoi | Adresse | Identifiant | Mot de passe |
|---|---|---|---|
| Grafana | http://localhost:3000 | `admin` | `GRAFANA_ADMIN_PASSWORD` |
| Prometheus | http://localhost:9090 | aucun | aucun |
| Jaeger (traces) | http://localhost:16686 | aucun | aucun |
| Console MinIO | http://localhost:9001 | `MINIO_ROOT_USER` | `MINIO_ROOT_PASSWORD` |
| Spark (suivi des requêtes) | http://localhost:4040 | aucun | aucun |

## Bases de données (pour pgAdmin, DBeaver, Compass)

| Base | Adresse | Identifiant | Mot de passe |
|---|---|---|---|
| PostgreSQL | `localhost`, port `POSTGRES_PORT` (5432 par défaut) | `POSTGRES_USER` | `POSTGRES_PASSWORD` |
| Base choisie | `POSTGRES_DB` | | |
| MongoDB | `localhost`, port `MONGO_PORT` (27017 par défaut) | `MONGO_INITDB_ROOT_USERNAME` | `MONGO_INITDB_ROOT_PASSWORD` |

Comptes de chaque service (un schéma, un rôle) :

| Rôle PostgreSQL | Mot de passe |
|---|---|
| `orders_svc` | `ORDERS_SVC_PASSWORD` |
| `inventory_svc` | `INVENTORY_SVC_PASSWORD` |
| `payments_svc` | `PAYMENTS_SVC_PASSWORD` |
| `auth_svc` | `AUTH_SVC_PASSWORD` |
| `catalog_svc` (MongoDB) | `CATALOG_SVC_PASSWORD` |

## Services et Kafka

Appelables en direct, sans passer par Kong (utile pour les tests) ; en usage normal, tout passe par Kong.

| Service | Adresse | Documentation |
|---|---|---|
| orders-service | http://localhost:8001 | `/docs` |
| stock-service | http://localhost:8002 | `/docs` |
| payment-service | http://localhost:8003 | `/docs` |
| catalog-service | http://localhost:8004 | `/docs`, GraphQL `/v1/graphql` |
| auth-service | http://localhost:8005 | `/docs` |
| dashboard-api | http://localhost:8006 | `/docs` |

Un service se vérifie par `GET /health`. Les appels protégés demandent `Authorization: Bearer <jeton>`.

| Kafka | Adresse depuis le PC |
|---|---|
| kafka-1 | `localhost:29092` |
| kafka-2 | `localhost:29093` |
| kafka-3 | `localhost:29094` |

Entre conteneurs : `kafka-1:19092,kafka-2:19092,kafka-3:19092`.

## Secrets techniques (aucun accès à saisir)

| Variable | Rôle |
|---|---|
| `JWT_SECRET` | clé de signature des jetons |
| `ORDERS_API_KEY`, `CATALOG_API_KEY` | clés d'API des comptes techniques |
| `PSEUDONYMIZATION_SALT`, `PSEUDO_SALT` | sel de l'empreinte des emails |
| `LAKE_ACCESS_KEY`, `LAKE_SECRET_KEY` | accès du pipeline au lac |
| `ANALYST_ACCESS_KEY`, `ANALYST_SECRET_KEY` | accès en lecture de l'analyste au lac |
| `LAKE_DB_PASSWORD` | compte de lecture seule du lac sur PostgreSQL |
