# Contrats (contract-first)

Écrits **avant** le code. Les services et l'UI s'y conforment ; la CI vérifie qu'ils restent valides.

| Dossier | Contenu |
|---|---|
| `openapi/` | Un fichier OpenAPI 3 par service REST (`orders.v1.yaml`, `stock.v1.yaml`, `payment.v1.yaml`, `auth.v1.yaml`, `dashboard.v1.yaml`). Toutes les routes sous `/v1`. |
| `graphql/` | `catalog.graphql` : schéma GraphQL du catalogue (requêtes + mutations produit). `catalog-public.graphql` : lecture seule sans jeton, produits actifs. |
| `events/` | Schémas JSON des événements Kafka (`order.created`, `stock.reserved`, `payment.refused`, `stock.released`…), un fichier par topic. |
