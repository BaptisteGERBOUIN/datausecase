# Market

Plateforme de données d'un e-commerce fictif d'accessoires high-tech (projet final du Mastère Spécialisé Data & Generative AI Engineering).

Elle reçoit des commandes, suit le stock et les paiements, calcule des alertes en temps réel, range les données dans un Data Lake et affiche le tout dans une application web.

## Ce qu'il y a dedans

| Partie | Outils |
|---|---|
| 5 services (commandes, stock, paiement, catalogue, auth) | Python, FastAPI, REST et GraphQL |
| Bases de données | PostgreSQL (commandes, stock, paiements, comptes), MongoDB (catalogue) |
| Porte d'entrée des API | Kong (jeton JWT, limite d'appels) |
| Temps réel | Kafka (3 brokers) et Spark Structured Streaming |
| Data Lake | MinIO et Delta Lake, 4 zones : raw, staging, curated, consumption |
| Suivi | Prometheus, Grafana, Jaeger |
| Application web | Dash |

## Lancer le projet

Il faut Docker Desktop (lancé) et PowerShell, à la racine du dépôt.

**1. Créer le fichier `.env`** (les mots de passe, jamais envoyés sur GitHub) :

```powershell
Copy-Item .env.example .env
```

Ouvre `.env` et remplace chaque `CHANGE_ME` par une valeur de ton choix. `JWT_SECRET` doit faire au moins 32 caractères. Évite `@ / : # %` dans les mots de passe.

**2. Tout démarrer en une commande** (le premier lancement prend plusieurs minutes) :

```powershell
docker compose up -d --build
```

**3. Vérifier :**

```powershell
docker compose ps -a
```

Les services doivent être `Up (healthy)`. Les petites tâches de démarrage (`*-migrate`, `kafka-init`…) sont `Exited (0)` : c'est normal, 0 veut dire « terminé sans erreur ».

## Où aller

| Quoi | Adresse |
|---|---|
| **Application** | http://localhost:8050 |
| Grafana | http://localhost:3000 |
| API (via Kong) | http://localhost:8000 |
| Jaeger (traces) | http://localhost:16686 |
| Console MinIO (Data Lake) | http://localhost:9001 |

Pour se connecter à l'application : `admin@market.example`, avec le mot de passe `DEMO_USERS_PASSWORD` de ton `.env`. Les autres comptes et les mots de passe de chaque outil sont dans la [fiche de connexion](docs/fiche-connexion.md).

## Générer du trafic

Sans trafic, les écrans bougent peu :

```powershell
docker compose run --rm generator --mode normal --duration 30
```

`--mode rush` simule un pic de commandes.

## Arrêter

```powershell
docker compose down        # garde les données
docker compose down -v     # efface tout, pour repartir de zéro
```

## Tester

```powershell
cd services/orders-service
pip install -r requirements.txt
python -m pytest -q
```

Les tests de chaque service, le parcours complet et les pannes tournent aussi à chaque envoi sur GitHub (onglet Actions).

## Documentation

| Document | Contenu |
|---|---|
| [Guide d'utilisation](docs/guide-utilisation.md) | utiliser l'application, pannes à provoquer, tests, dépannage |
| [Schéma d'architecture](docs/architecture/schema-architecture.md) | comment les pièces s'assemblent |
| [Schémas de données](docs/donnees/schemas-de-donnees.md) | tables, collection, événements, Data Lake |
| [Documentation des API](docs/api/README.md) | routes, droits, exemples |
| [Fiches de décision (ADR)](docs/adr/) | pourquoi chaque choix technique |
| [Fiche de connexion](docs/fiche-connexion.md) | adresses et mots de passe à chercher dans `.env` |
| [Plan du dépôt](docs/architecture/architecture.md) | dossiers et organisation d'un service |

## Dossiers

| Dossier | Rôle |
|---|---|
| `services/` | un dossier par microservice |
| `data/` | Kafka, générateur de trafic, Spark, Data Lake, API du tableau de bord |
| `contracts/` | contrats des API et des événements, écrits avant le code |
| `gateway/` | configuration de Kong |
| `observability/` | Prometheus et Grafana |
| `ui/` | l'application web |
| `ci/` | tests de bout en bout et intégration continue |
| `scripts/` | sauvegarde, restauration, charge, pannes |
| `docs/` | documentation |
