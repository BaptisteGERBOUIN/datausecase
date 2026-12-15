# Schémas de données

Quatre familles de données : PostgreSQL (transactions), MongoDB (catalogue), Kafka (événements) et le Data Lake (analyse). Les prix et montants sont des **entiers en centimes** partout.

## 1. PostgreSQL : un schéma et un rôle par service

Un serveur, quatre schémas. Chaque service se connecte avec son propre rôle SQL et ne voit que son schéma. Il n'y a **aucune clé étrangère entre schémas** : `product_id` et `order_id` sont des liens vérifiés par le code.

```mermaid
erDiagram
    CUSTOMERS ||--o{ ORDERS : passe
    ORDERS ||--|{ ORDER_ITEMS : contient
    ORDERS ||--|| ORDER_KEYS : "clé d'idempotence"
    WAREHOUSES ||--o{ STOCK : range
    RESERVATIONS ||--|{ RESERVATION_ITEMS : contient
    STOCK ||--o{ RESERVATION_ITEMS : réservé
    USERS ||--o{ USER_ROLES : a
    ROLES ||--o{ USER_ROLES : donne

    CUSTOMERS {
        int id PK
        string name
        string email
        int user_id "unique, lien vers auth.users"
    }
    ORDERS {
        int id PK
        int customer_id FK
        string status
        int total_cents
        timestamptz created_at "clé de partition (par mois)"
        string idempotency_key
        string failure_reason
    }
    ORDER_ITEMS {
        int id PK
        int order_id FK
        int product_id "lien vers le catalogue"
        int quantity
        int unit_price_cents
    }
    ORDER_KEYS {
        int order_id PK
        string idempotency_key UK
    }
    WAREHOUSES {
        int id PK
        string name
        int capacity_units
    }
    STOCK {
        int product_id PK
        int warehouse_id FK
        int quantity "CHECK quantity >= 0"
    }
    RESERVATIONS {
        int order_id PK
        string status "reserved ou released"
    }
    RESERVATION_ITEMS {
        int order_id PK
        int product_id PK
        int quantity
    }
    USERS {
        int id PK
        string email
        string password_hash "bcrypt"
        bool is_active
        string name
    }
    ROLES {
        int id PK
        string name
    }
    USER_ROLES {
        int user_id PK
        int role_id PK
    }
    PAYMENTS {
        int id PK
        int order_id UK "un paiement par commande"
        int amount_cents
        string status "CHECK accepted ou refused"
    }
```

| Schéma | Rôle SQL | Tables | Service |
|---|---|---|---|
| `orders` | `orders_svc` | `customers`, `orders` (partitionnée par mois), `order_items`, `order_keys` | orders-service |
| `inventory` | `inventory_svc` | `warehouses`, `stock`, `reservations`, `reservation_items` | stock-service |
| `payments` | `payments_svc` | `payments` | payment-service |
| `auth` | `auth_svc` | `users`, `roles`, `user_roles` | auth-service |

Statuts d'une commande : `en_attente`, `payee`, `en_preparation`, `livree`, `paiement_echec`, `annulee`, `compensation_en_attente`.

### Garanties portées par la base

| Garantie | Mécanisme |
|---|---|
| Le stock ne descend jamais sous zéro | `CHECK (quantity >= 0)` et décrément conditionnel `WHERE quantity >= n` |
| Une commande s'enregistre en entier ou pas du tout | une transaction pour la commande et ses lignes ; réservation de tout le panier en une transaction |
| Un seul paiement par commande | `UNIQUE (order_id)` |
| Un statut de paiement valide | `CHECK (status IN ('accepted','refused'))` |
| Une demande rejouée ne crée pas deux commandes | `order_keys.idempotency_key` unique, remplie par un déclencheur |
| Un service ne lit pas les tables d'un autre | un rôle SQL par service, sans droit sur les autres schémas |

Les évolutions de schéma passent par des migrations Alembic (`services/*/alembic/versions/`) : jamais de modification d'une migration déjà appliquée. Index, partitionnement, EXPLAIN, sauvegarde : [postgresql.md](../dossier-technique/postgresql.md).

## 2. MongoDB : le catalogue

Base `market`, collection `catalog`, un document par produit :

```json
{
  "product_id": 1,
  "name": "Casque Aria Pro",
  "category": "casque",
  "price_cents": 24990,
  "status": "active",
  "attributes": { "autonomie_h": 40, "reduction_bruit": true }
}
```

| Champ | Règle (validateur MongoDB) |
|---|---|
| `product_id` | entier ≥ 1, attribué par l'application, **unique** |
| `name` | texte non vide |
| `category` | `casque`, `enceinte`, `souris`, `chargeur`, `cable` |
| `price_cents` | entier ≥ 0 |
| `status` | `active` ou `inactive` (un produit commandé s'archive, il ne se supprime pas) |
| `attributes` | objet libre : chaque catégorie a ses propres caractéristiques |

Index : `product_id` (unique), `(category, status)`, et un index texte `catalog_text` sur le nom et la catégorie (recherche par mot, en français).

Le lien `stock.product_id` ↔ `catalog.product_id` n'est vérifié par aucune des deux bases.

## 3. Kafka : les événements

Enveloppe commune : `event_id` (UUID), `type`, `occurred_at` (ISO 8601 UTC), `payload`. Un schéma JSON par topic dans `contracts/events/`.

| Topic | Types | Clé de partition |
|---|---|---|
| `orders.events` | `order.created`, `order.paid`, `order.cancelled` | `order_id` |
| `payments.events` | `payment.accepted`, `payment.refused` | `order_id` |
| `stock.events` | `stock.reserved`, `stock.released`, `stock.updated` | `order_id` (`product_id` pour `stock.updated`) |
| `logistics.movements` | `warehouse.movement`, `delivery.completed` | `warehouse_id` |
| `clickstream` | `page_view`, `add_to_cart` | `session_id` |
| `metrics.orders` | résultat Spark, une ligne par fenêtre | `window_start` |
| `alerts` | résultat Spark, une ligne par alerte | `alert_id` |

Chaque topic a 3 partitions et 3 copies. `payload.source` dit qui a produit l'événement : `orders-service` (vraie commande) ou `generator` (trafic simulé).

## 4. Data Lake : les jeux de données

Format Delta sur MinIO. La liste complète avec provenance, responsable et données personnelles est dans le [catalogue de données](../dossier-technique/catalogue-donnees.md).

| Zone | Jeux de données |
|---|---|
| raw | `orders`, `order_items`, `customers`, `payments`, `stock`, `warehouses`, `catalog`, `events` |
| staging | `products`, `warehouses`, `customers` (email pseudonymisé), `stock`, `orders`, `order_items`, `events` |
| curated | `order_lines`, `warehouse_fill`, `warehouse_movements` |
| consumption | `revenue_by_day`, `revenue_by_category`, `top_products`, `low_stock`, `warehouse_fill` |

Protection des données personnelles : l'email est remplacé par une empreinte salée dès la zone staging ; le nom n'est pas recopié ; il n'y a d'email en clair que dans raw, réservé au pipeline. Les lignes en erreur vont en quarantaine avec la raison.

## 5. Autres contrats de données

| Contrat | Fichier |
|---|---|
| API REST (5 services) | `contracts/openapi/*.yaml` |
| GraphQL du catalogue (protégé et public) | `contracts/graphql/*.graphql` |
| Événements Kafka | `contracts/events/*.schema.json` |

Voir [documentation des API](../api/README.md).
