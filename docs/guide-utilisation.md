# Guide d'utilisation

Pour installer, lancer, utiliser et vérifier la plateforme Market. Les commandes se tapent à la racine du dépôt, dans PowerShell.

## 1. Installer et lancer

Prérequis : Docker Desktop lancé, avec beaucoup de mémoire disponible (la plateforme démarre une trentaine de conteneurs dont Kafka, Spark et MongoDB).

```powershell
Copy-Item .env.example .env
```

Ouvre `.env` et remplace chaque `CHANGE_ME` par une vraie valeur. Évite les caractères `@ / : # %` dans les mots de passe (ils sont insérés dans des adresses de connexion). `JWT_SECRET` doit faire au moins 32 caractères. `.env` n'est jamais versionné.

```powershell
docker compose up -d --build
docker compose up -d --wait kong ui
```

Le premier démarrage prend plusieurs minutes (téléchargement des images). Vérifie l'état :

```powershell
docker compose ps -a
```

- Les services sont `Up (healthy)`.
- Les jobs (`*-migrate`, `catalog-seed`, `kafka-init`, `minio-init`, `lake-db-init`…) sont `Exited (0)` : c'est normal, 0 veut dire « terminé sans erreur ». Un autre code : `docker compose logs <service>`.

| Besoin | Commande |
|---|---|
| Arrêter, en gardant les données | `docker compose down` |
| Repartir de zéro (**efface toutes les données**) | `docker compose down -v` |
| Logs d'un service | `docker compose logs -f <service>` |
| Reconstruire un service après une modification | `docker compose build <service>` puis `docker compose up -d <service>` |

Si `docker compose build` échoue dans Git Bash, utilise PowerShell. Après avoir recréé un service, redémarre Kong (`docker compose restart kong`) : il garde en cache l'ancienne adresse.

## 2. Où aller

| Quoi | Adresse |
|---|---|
| Application Market | http://localhost:8050 |
| Grafana | http://localhost:3000 |
| Jaeger (traces) | http://localhost:16686 |
| Console MinIO (Data Lake) | http://localhost:9001 |
| Prometheus | http://localhost:9090 |
| Spark (suivi des requêtes) | http://localhost:4040 |
| API (via Kong) | http://localhost:8000 |

Les identifiants et les ports des bases sont dans la [fiche de connexion](fiche-connexion.md).

## 3. Utiliser l'application

Connexion par email et mot de passe. Les onglets visibles dépendent du rôle.

| Compte | Rôle | Onglets |
|---|---|---|
| `admin@market.example` | admin | tous |
| `camille.catalogue@market.example` | catalog_manager | Vue d'ensemble, Catalogue, Observabilité |
| `lea.analyste@market.example` | analyst | Vue d'ensemble, Commandes (lecture), Catalogue, Logistique, Observabilité |
| `louis.logistique@market.example` | logistics | idem, avec modification du stock et préparation des commandes |
| `client@market.example` | customer | Boutique, Mes commandes |

Mot de passe des comptes de démonstration : la valeur de `DEMO_USERS_PASSWORD` dans `.env`.

| Onglet | Ce qu'il montre | Actions |
|---|---|---|
| Vue d'ensemble | chiffres du jour, commandes par heure, alertes en direct (rafraîchi chaque seconde) | lecture |
| Commandes | commandes récentes et leur statut | passer une commande (le stock restant et l'alerte attendue s'affichent avant de valider), faire avancer la préparation |
| Catalogue | produits, prix, stock, recherche par mot | créer, modifier, archiver, supprimer un produit |
| Logistique | entrepôts, taux de remplissage, chiffres du Data Lake | modifier le stock |
| Observabilité | santé de chaque service, graphiques Grafana intégrés | lecture |
| Accès et rôles | comptes et rôles | créer un utilisateur, attribuer un rôle (admin) |
| Boutique et Mes commandes | catalogue sans compte, panier, commande, ses commandes | inscription, commande |

## 4. Générer du trafic

Sans trafic, les écrans et les alertes ne bougent pas beaucoup.

```powershell
docker compose run --rm generator --mode normal --duration 30
docker compose run --rm generator --mode rush --duration 30
```

`normal` envoie une commande toutes les 2 à 3 secondes ; `rush` simule un pic (Black Friday). `--seed 42` rend le trafic reproductible. Les alertes arrivent dans la Vue d'ensemble et dans le topic `alerts`.

```powershell
docker compose exec kafka-1 /opt/kafka/bin/kafka-console-consumer.sh --bootstrap-server localhost:19092 --topic alerts --from-beginning
```

## 5. Data Lake

```powershell
docker compose run --rm lakehouse                       # tout le pipeline
docker compose run --rm lakehouse --stage show          # résultats, rapport qualité, quarantaine
docker compose run --rm lakehouse --stage time-travel   # écraser une table puis revenir en arrière
docker compose run --rm lakehouse --stage catalog       # catalogue de données
docker compose run --rm lakehouse --stage optimize      # regrouper les petits fichiers
```

Le Data Lake est rafraîchi à la demande, pas en continu.

## 6. Scénarios de panne

| Scénario | Commande | Ce qu'on observe |
|---|---|---|
| Paiement refusé | commande de plus de 200 € dans l'onglet Commandes | statut « paiement en échec », stock rendu |
| Circuit breaker | `docker compose stop payment-service`, puis 4 commandes | le 4ᵉ appel échoue en 0,1 s, `/health` d'orders montre `open` ; `docker compose start payment-service` |
| Service dégradé | `docker compose stop stock-service` | passe en « dégradé » dans l'onglet Observabilité et dans Grafana, alerte en 10 s |
| Un exemplaire de Commandes | `bash scripts/panne.sh` | les clients ne voient aucune erreur |
| Un broker Kafka | `docker compose stop kafka-3` puis le générateur | 0 échec ; `docker compose start kafka-3` |
| Deux brokers Kafka | `docker compose stop kafka-2 kafka-3` | les écritures sont refusées (cohérence avant disponibilité) ; relancer les deux |
| Reprise de Spark | `docker compose stop spark-streaming`, générateur, `docker compose start spark-streaming` | le retard monte puis redescend, sans doublon d'alerte |

## 7. Tests

| Quoi | Commande |
|---|---|
| Un service | `cd services/orders-service`, `pip install -r requirements.txt`, `python -m pytest -q` |
| Spark (streaming) | `docker compose run --rm --no-deps --entrypoint python3 spark-streaming -m pytest -q` |
| Spark (lac) | `docker compose run --rm --no-deps --entrypoint python3 lakehouse -m pytest -q` |
| Parcours complet et pannes | voir [ci/README.md](../ci/README.md) |
| Contrats | `python ci/valider_contrats.py` |

La CI GitHub rejoue tout à chaque envoi (onglet Actions).

## 8. Sauvegarde, performance, charge

| Quoi | Commande | Détails |
|---|---|---|
| Sauvegarde PostgreSQL et MongoDB | `bash scripts/sauvegarde.sh` | [postgresql.md](dossier-technique/postgresql.md) |
| Restauration dans une copie | `bash scripts/restauration.sh sauvegardes/<date>` | compare le nombre de lignes avec la source |
| EXPLAIN avant et après index | `bash scripts/explain.sh` | |
| Test de charge | `bash scripts/charge.sh base` ou `api` | |
| Mesure du délai événement → alerte | `docker compose exec -T orders-service python - 40 1 < scripts/latence.py` | [disponibilité et performance](dossier-technique/disponibilite-performance.md) |

## 9. Dépannage

| Symptôme | Cause probable | Solution |
|---|---|---|
| `port is already allocated` sur 5432 ou 27017 | une base locale occupe le port | `POSTGRES_PORT=5433` ou `MONGO_PORT=27018` dans `.env` |
| Mot de passe changé dans `.env` mais refusé | les bases lisent leurs comptes au premier démarrage seulement | `docker compose down -v` puis `up` (efface les données) |
| `502` ou « réponse invalide de l'amont » par Kong | Kong garde l'ancienne adresse d'un conteneur recréé | `docker compose restart kong` |
| Un conteneur reste `Exited (1)` | une migration ou un job a échoué | `docker compose logs <service>` |
| L'écran n'affiche aucune alerte | pas de trafic | lancer le générateur (section 4) |
| `429` | limite d'appels de Kong dépassée | attendre une minute |
| Le démarrage est lent ou des conteneurs sont tués | mémoire insuffisante pour Docker | augmenter la mémoire de Docker Desktop, fermer d'autres applications |

## 10. Sécurité

- Aucun mot de passe dans le dépôt : tout est dans `.env`, qui est ignoré par Git. Le dépôt ne contient que `.env.example` (valeurs `CHANGE_ME`).
- Les sauvegardes contiennent des données personnelles : `sauvegardes/` est ignoré par Git.
- Les mots de passe sont hachés (bcrypt). Le jeton JWT dure 15 minutes.
