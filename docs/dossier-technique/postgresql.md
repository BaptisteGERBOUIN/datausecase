# PostgreSQL : index, partitionnement, sauvegarde, charge

Mesures du 14/12/2026, sur un PostgreSQL 16 en conteneur, sur un seul PC.

## 1. Index, avec EXPLAIN avant et après

Jeu de test : base séparée `market_bench`, 1 000 000 de commandes, 2 000 000 de lignes, 10 000 clients.
Pour tout refaire : `bash scripts/explain.sh`. Les plans complets sont dans `explain/`.

| Requête | Sans les index | Avec les index | Partitionnée |
|---|---|---|---|
| Q1 : 20 dernières commandes | 117 ms (lecture complète) | 0,10 ms | 0,66 ms |
| Q2 : 20 derniers paiements en échec | 52 ms | 0,12 ms | 0,89 ms |
| Q3 : commandes d'un client | 0,31 ms | 0,12 ms | 0,76 ms |
| Q4 : dernières lignes d'un produit | 1,05 ms | 0,12 ms | 0,07 ms |
| Q5 : ventes d'un mois | 61 ms | 61 ms | 43 ms |
| Q6 : une commande par son numéro | 0,07 ms | 0,06 ms | 0,61 ms |

Index ajoutés (migration `0007`), chacun pour une requête de l'application :

| Index | Sert à |
|---|---|
| `orders (created_at DESC, id DESC)` | liste des commandes récentes |
| `orders (status, created_at DESC, id DESC)` | filtre par statut, reprise des commandes bloquées |
| `orders (customer_id, created_at DESC, id DESC)` | « Mes commandes » ; remplace l'index sur `customer_id` seul |
| `order_items (product_id, order_id)` | filtre par produit, contrôle avant suppression d'un produit |

Dans `payments`, l'index sur `order_id` doublait la contrainte d'unicité : il est supprimé.

## 2. Partitionnement de `orders` par mois

Migration `0008` : `orders` est découpée par `created_at`, une partition par mois de 2026 et 2027, plus une partition par défaut.

**Ce qu'on y gagne.** Une requête sur une période ne lit que les mois concernés (Q5 : seule `orders_2026_11` est lue). Un mois ancien peut être détaché et archivé sans supprimer les lignes une à une.

**Ce qu'on y perd.** Les requêtes sans critère de date parcourent l'index de chacune des 25 partitions : elles restent sous la milliseconde, mais sont plus lentes qu'avec une seule table.

**Choix.** Au volume actuel, les index suffisent. Le partitionnement se justifie pour l'archivage et les analyses par période quand l'historique grossit.

**La difficulté.** Sur une table partitionnée, PostgreSQL ne garantit l'unicité que si elle contient la colonne de partition. La clé primaire devient `(id, created_at)`, ce qui casserait deux garanties : une clé d'idempotence unique et la clé étrangère de `order_items`. Une petite table non partitionnée, `order_keys (order_id, idempotency_key)`, les rétablit. Un déclencheur la remplit à chaque nouvelle commande.

La migration a été testée dans les deux sens sur un million de commandes, puis appliquée à la base du projet sans perte.

## 3. Sauvegarde et restauration

```bash
bash scripts/sauvegarde.sh
bash scripts/restauration.sh sauvegardes/<date>
```

- Sauvegardés : PostgreSQL (`pg_dump` et les rôles, sans les mots de passe) et MongoDB (`mongodump`).
- La restauration se fait dans une **copie** (`market_restauration`), puis compare le nombre de lignes avec la source. Rien n'est écrasé.
- Test du 14/12 : 7 comptes, 19 commandes, 19 lignes, 20 stocks, 8 paiements, 20 produits : identiques.
- `sauvegardes/` contient des données personnelles : le dossier est exclu de Git.

**Limites.** Sauvegarde manuelle et locale. En production : sauvegarde planifiée, copie hors du serveur, chiffrement, et archivage des journaux (WAL) pour revenir à une heure précise. MinIO n'est pas sauvegardé.

## 4. Test de charge

**Base** (`bash scripts/charge.sh base`, après `explain.sh`) : `pgbench`, 20 clients, 30 s, 90 % de lectures et 10 % d'écritures sur un million de commandes.

| Transactions | Débit | Latence moyenne | Échecs |
|---|---|---|---|
| 55 945 | 1 866 /s | 10,7 ms | 0 |

**API** (`bash scripts/charge.sh api`) : k6, 30 utilisateurs simultanés, liste des commandes et catalogue public, en direct sur les services pour ne pas mesurer la limite d'appels de la gateway.

| | Avant | Après |
|---|---|---|
| Requêtes par seconde | 34 | 151 |
| p95 | 1,93 s | 436 ms |
| p99 | 2,49 s | 512 ms |
| Erreurs | 0 % | 0 % |

**Cause trouvée.** La liste des commandes faisait deux requêtes SQL par commande (41 pour 20 commandes). Les clients et les lignes sont désormais chargés en bloc : 3 requêtes.

**Limites.** Un seul PC fait tourner la charge et toute la plateforme : les chiffres servent à comparer avant et après, pas à dimensionner une production.
