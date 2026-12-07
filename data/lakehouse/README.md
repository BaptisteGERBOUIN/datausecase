# Data Lake (MinIO + Delta Lake + Spark)

Stockage objet : MinIO, bucket `lake`. Format : Delta Lake 3.2.1 sur Spark 3.5.3. Le pipeline est un traitement **par lot**, lancé à la demande ; l'ingestion des événements Kafka utilise un flux « tout ce qui est disponible puis stop » avec checkpoint.

## Les 4 zones

```
PostgreSQL (6 tables) ─┐
MongoDB (catalogue) ───┼─► raw ──► staging ──► curated ──► consumption ──► dashboard-api (à venir)
Kafka (5 topics) ──────┘            │
                                    └─► quarantine (lignes en erreur)
```

| Zone | Contenu | Quand une donnée y entre | Qui y accède |
|---|---|---|---|
| `raw` | Copies telles quelles des sources, avec la date d'ingestion | Dès qu'elle est extraite, sans aucun contrôle | Pipeline seulement (contient noms et emails) |
| `staging` | Données typées, contrôlées, dédoublonnées, email remplacé par une empreinte | Si elle passe **tous** les contrôles qualité ; sinon elle va en `quarantine` avec la raison | Pipeline |
| `curated` | Données jointes et enrichies (ventes, remplissage, mouvements) | Quand les jointures métier sont possibles, à partir de `staging` uniquement | Pipeline, analystes en lecture |
| `consumption` | Agrégats prêts à afficher | Quand l'indicateur est demandé par une équipe, à partir de `curated` ou `staging` | Analystes en lecture, `dashboard-api` |

## Contrôles qualité

Valeurs vides, doublons, références inconnues (client, commande, produit, entrepôt), quantités et montants négatifs, statuts et types d'événement inconnus, dates invalides, messages illisibles. Chaque passage écrit un rapport (`quality/report`) : total, valides, rejetés. La liste complète est dans `rules.py`.

## Données personnelles

L'email est remplacé par `SHA-256(sel + email en minuscules)` à l'entrée de `staging` ; le nom n'est pas recopié. Le sel est dans `.env` (`PSEUDO_SALT`). C'est une **pseudonymisation**, pas une anonymisation : avec le sel et un email, on retrouve l'empreinte.

## Comptes et droits

| Compte | Où | Droits |
|---|---|---|
| `lakehouse_reader` | PostgreSQL | lecture des 6 tables utiles, aucun accès au schéma `auth` |
| `lakehouse_reader` | MongoDB | lecture de la base `market` |
| `lakehouse` | MinIO | lecture et écriture du bucket `lake` |
| `analyste` | MinIO | lecture seule de `curated/` et `consumption/` |

## Commandes

```
docker compose up -d minio
docker compose run --rm lakehouse                      # tout le pipeline
docker compose run --rm lakehouse --stage show         # résultats, rapport qualité, quarantaine
docker compose run --rm lakehouse --stage time-travel  # écraser une table puis la restaurer
docker compose run --rm lakehouse --stage optimize     # regrouper les petits fichiers
docker compose run --rm lakehouse --stage catalog      # catalogue de données
```

Les étapes `raw`, `staging`, `curated` et `consumption` peuvent être lancées seules. Console MinIO : http://localhost:9001 (compte d'administration du `.env`).

Événements mal formés pour la démonstration :

```
docker compose run --rm --no-deps generator --duration 10 --bad-rate 0.5
```

Tests : `docker compose run --rm --no-deps --entrypoint python3 lakehouse -m pytest -q`

## Limites

- Chaque passage recalcule `staging`, `curated` et `consumption` en entier : suffisant pour ce volume, à rendre incrémental au-delà.
- Pas de planification automatique : le pipeline se lance à la main.
- L'image MinIO officielle n'est plus publiée : on utilise `bitnamilegacy/minio`, figée et non maintenue.
- Pas de chiffrement entre le pipeline, MinIO et les bases (réseau Docker local).
- Les droits MinIO sont par dossier, pas par ligne ni par colonne.
