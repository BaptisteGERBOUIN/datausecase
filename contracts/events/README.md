# Contrat des événements Kafka

Chaque message est un JSON avec les mêmes quatre champs de base : `event_id` (UUID), `type`, `occurred_at` (ISO 8601, UTC) et `payload`. Le champ `payload.source` dit qui a produit l'événement (`orders-service` pour une vraie commande, `generator` pour le trafic simulé).

| Topic | Types d'événements | Clé | Produit par |
|---|---|---|---|
| `orders.events` | `order.created`, `order.paid`, `order.cancelled` | `order_id` | orders-service, générateur |
| `payments.events` | `payment.accepted`, `payment.refused` | `order_id` | orders-service, générateur |
| `stock.events` | `stock.reserved`, `stock.released`, `stock.updated` | `order_id` (`product_id` pour `stock.updated`) | orders-service, générateur |
| `logistics.movements` | `warehouse.movement`, `delivery.completed` | `warehouse_id` | générateur |
| `clickstream` | `page_view`, `add_to_cart` | `session_id` | générateur |
| `metrics.orders` | une ligne par fenêtre (pas un événement) | `window_start` | Spark Streaming |
| `alerts` | une ligne par alerte (pas un événement) | `alert_id` | Spark Streaming |

Les deux derniers topics sont des **résultats** calculés par Spark : leurs messages n'ont pas l'enveloppe commune. Un message est ré-émis quand sa fenêtre change ; le lecteur garde le dernier de chaque clé.

La clé décide de la partition : tous les événements d'une même clé arrivent dans l'ordre. Un schéma JSON par topic : `<topic>.schema.json`.
