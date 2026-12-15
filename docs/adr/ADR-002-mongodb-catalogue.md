# ADR-002 — MongoDB pour le catalogue

**Statut :** acceptée

## Contexte

Chaque catégorie de produit a ses propres caractéristiques : autonomie et réduction de bruit pour un casque, DPI pour une souris, puissance en watts pour un chargeur, longueur pour un câble. Le catalogue est beaucoup lu et peu modifié.

## Options

| Option | Forces | Faiblesses |
|---|---|---|
| **MongoDB** | Un document par produit, champ `attributes` libre, validateur de schéma pour les champs communs | Pas de clé étrangère, pas de transaction entre services |
| PostgreSQL avec une colonne `jsonb` | Une seule technologie | On perd l'intérêt de montrer deux familles de bases ; le catalogue partagerait le serveur des données transactionnelles |
| PostgreSQL avec une table par catégorie | Schéma strict | Une nouvelle catégorie demande une migration et une table |

## Décision

MongoDB 7, base `market`, collection `catalog`.

- Un validateur impose les champs communs (`product_id`, nom, catégorie, prix en centimes) ; `attributes` reste libre.
- Un index unique protège `product_id` ; `explain()` montre un `IXSCAN`.
- Un **index texte** sur le nom et la catégorie (en français : « enceintes » trouve « Enceinte », les accents sont ignorés) sert la recherche par mot : `products(search: "casque")` en GraphQL, et un champ de recherche dans l'onglet Catalogue.
- Le lien avec PostgreSQL (`stock.product_id`) n'est vérifié par aucune base : c'est le code qui contrôle l'existence du produit via l'API du catalogue.
- Côté CAP/BASE : pour un catalogue très lu, on accepte une cohérence plus souple au profit de la souplesse du schéma. Stock et paiements restent en PostgreSQL.

## Conséquences

- Un produit commandé ne se supprime pas : il s'archive, pour ne pas laisser des commandes qui pointent vers rien.
- Le catalogue est lisible sans compte par une route publique en lecture seule (produits actifs, nombre d'alias GraphQL limité).
- Plan B : si le schéma se stabilisait, `jsonb` dans PostgreSQL suffirait.
