# ADR-003 — Partitionnement des commandes par mois

**Statut :** acceptée

## Contexte

La table `orders.orders` grossit avec le temps. Les analyses se font souvent par période (ventes d'un mois) et les mois anciens pourraient être archivés. Sur une table partitionnée, PostgreSQL ne garantit l'unicité que si elle contient la colonne de partition : la clé primaire devient `(id, created_at)`.

Cela casse deux garanties : la clé d'idempotence unique et la clé étrangère de `order_items`.

## Options

| Option | Forces | Faiblesses |
|---|---|---|
| Ne pas partitionner, seulement des index | Simple, rapide sur toutes les requêtes | Archivage d'un mois = suppression ligne à ligne |
| **Partitionner par mois et ajouter `order_keys`** | Une requête sur une période ne lit que les mois concernés ; un mois se détache sans suppression | Un peu plus lent sans critère de date ; une table de plus |
| Partitionner par hachage du client | Répartit la charge | Ne sert ni les analyses par période, ni l'archivage |

## Décision

Partitionnement par mois sur `created_at` (2026 et 2027, plus une partition par défaut). La petite table `orders.order_keys (order_id, idempotency_key)`, non partitionnée, rétablit l'unicité de la clé d'idempotence et la clé étrangère de `order_items`. Un déclencheur la remplit à chaque insertion.

Mesures sur un million de commandes (voir `postgresql.md`) :

| Requête | Index seuls | Partitionnée |
|---|---|---|
| Ventes d'un mois | 61 ms | 43 ms |
| 20 dernières commandes | 0,10 ms | 0,66 ms |

## Conséquences

- Au volume actuel, les index suffisent ; le partitionnement se justifie par l'archivage et l'historique qui grossit. Le choix est assumé, avec son coût (requêtes sans date plus lentes, restant sous la milliseconde).
- Il faut créer les partitions des mois suivants (ou les confier à la partition par défaut).
- La migration `0008` a été testée dans les deux sens, puis appliquée à la base du projet sans perte.
