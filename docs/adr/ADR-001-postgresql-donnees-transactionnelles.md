# ADR-001 — PostgreSQL pour les commandes, le stock et les paiements

**Statut :** acceptée

## Contexte

Une commande modifie un stock et déclenche un paiement. Ces données ont des relations fortes (une commande a des lignes, un stock ne descend jamais sous zéro, un paiement correspond à une seule commande) et doivent rester exactes même si deux clients commandent le dernier article en même temps.

## Options

| Option | Forces | Faiblesses |
|---|---|---|
| **PostgreSQL** | Transactions ACID, contraintes (`CHECK`, `UNIQUE`, clés étrangères), index, `EXPLAIN`, partitionnement | Une seule base à écrire en premier : on ne passe pas à l'échelle en ajoutant des nœuds d'écriture |
| MongoDB | Schéma souple, bonne montée en charge en lecture | Contraintes d'intégrité faibles, jointures peu naturelles, transactions multi-documents plus lourdes |
| Cassandra | Écriture très rapide et répartie, très disponible | Pas de jointure, pas de transaction classique, modélisation par requête : trop lourd pour un décrément de stock exact |

## Décision

PostgreSQL 16. Dans le théorème CAP, ces données privilégient la **cohérence** : mieux vaut refuser une commande que vendre deux fois le dernier article.

- Un schéma et un rôle SQL par service (`orders`, `inventory`, `payments`, `auth`) : chaque service ne voit que ses tables.
- Le stock se décrémente en une requête (`UPDATE ... WHERE quantity >= n`), avec `CHECK (quantity >= 0)` en dernier recours.
- Les montants sont des entiers en centimes : aucun arrondi.
- Pas de clé étrangère entre services : `product_id` et `order_id` sont vérifiés par le code (Saga, ADR-004).
- **Un produit = un seul entrepôt** (clé primaire `product_id` dans `inventory.stock`). Simplification assumée : la réservation n'a qu'une ligne à décrémenter.

## Conséquences

- Les évolutions de schéma passent par des migrations Alembic, jamais par une modification d'un script déjà appliqué.
- Un seul serveur PostgreSQL : c'est un point unique de panne dans la démonstration (voir `disponibilite-performance.md`). En production : réplication et bascule.
- Plan B si le jury demande plusieurs entrepôts par produit : clé `(product_id, warehouse_id)` et une règle de choix d'entrepôt dans la Saga, par une nouvelle migration.
