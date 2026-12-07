# Catalogue de données

Version lisible de `data/lakehouse/catalog.py`. La date de mise à jour, le nombre de lignes et la version Delta de chaque jeu sont calculés à chaque passage du pipeline et stockés dans `lake/catalog/datasets` (`docker compose run --rm lakehouse --stage catalog`).

| Zone | Jeu de données | Contenu | Provenance | Responsable | Données personnelles |
|---|---|---|---|---|---|
| raw | `orders` | Commandes telles quelles | PostgreSQL orders.orders | orders-service | non |
| raw | `order_items` | Lignes de commande telles quelles | PostgreSQL orders.order_items | orders-service | non |
| raw | `customers` | Clients tels quels, accès réservé | PostgreSQL orders.customers | orders-service | oui (nom, email) |
| raw | `payments` | Paiements tels quels | PostgreSQL payments.payments | payment-service | non |
| raw | `stock` | Stock par produit | PostgreSQL inventory.stock | stock-service | non |
| raw | `warehouses` | Entrepôts | PostgreSQL inventory.warehouses | stock-service | non |
| raw | `catalog` | Fiches produits | MongoDB market.catalog | catalog-service | non |
| raw | `events` | Messages bruts | Kafka (5 topics) | plateforme data | non (identifiants client) |
| staging | `products` | Produits contrôlés | raw/catalog | catalog-service | non |
| staging | `warehouses` | Entrepôts contrôlés | raw/warehouses | stock-service | non |
| staging | `customers` | Identifiant et empreinte de l'email | raw/customers | orders-service | pseudonymisé |
| staging | `stock` | Stock contrôlé | raw/stock | stock-service | non |
| staging | `orders` | Commandes contrôlées | raw/orders | orders-service | non |
| staging | `order_items` | Lignes contrôlées | raw/order_items | orders-service | non |
| staging | `events` | Événements typés et dédoublonnés | raw/events | plateforme data | non (identifiants client) |
| curated | `order_lines` | Ventes enrichies | staging orders, order_items, products, customers | analyst | pseudonymisé |
| curated | `warehouse_fill` | Taux de remplissage | staging stock, warehouses | logistics | non |
| curated | `warehouse_movements` | Entrées et sorties par jour | staging/events | logistics | non |
| consumption | `revenue_by_day` | Chiffre d'affaires et panier moyen par jour | curated/order_lines | analyst | non |
| consumption | `revenue_by_category` | Ventes par catégorie | curated/order_lines | analyst | non |
| consumption | `top_products` | Produits les plus vendus | curated/order_lines | analyst | non |
| consumption | `low_stock` | Produits en tension | staging stock, products | logistics | non |
| consumption | `warehouse_fill` | Remplissage des entrepôts | curated/warehouse_fill | logistics | non |
