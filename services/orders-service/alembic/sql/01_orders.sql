-- =====================================================================
-- Market — schéma "orders" (service Commandes)
-- Tables : customers, orders, order_items
-- Script idempotent : peut être relancé sans erreur.
-- =====================================================================

CREATE SCHEMA IF NOT EXISTS orders;

-- Clients du site (≠ auth.users : aucun lien entre eux)
CREATE TABLE IF NOT EXISTS orders.customers (
    id    serial PRIMARY KEY,
    name  text NOT NULL,
    email text NOT NULL UNIQUE
);

-- Une commande appartient à un client (N commandes -> 1 client)
CREATE TABLE IF NOT EXISTS orders.orders (
    id          serial PRIMARY KEY,
    customer_id integer     NOT NULL REFERENCES orders.customers (id),
    status      text        NOT NULL,
    total_cents integer     NOT NULL CHECK (total_cents >= 0),
    created_at  timestamptz NOT NULL DEFAULT now()
);

-- Une ligne de commande appartient à une commande (N lignes -> 1 commande)
CREATE TABLE IF NOT EXISTS orders.order_items (
    id               serial PRIMARY KEY,
    order_id         integer NOT NULL REFERENCES orders.orders (id),
    product_id       integer NOT NULL,  -- réf. applicative -> MongoDB catalog.product_id (PAS de FK)
    quantity         integer NOT NULL CHECK (quantity > 0),
    unit_price_cents integer NOT NULL CHECK (unit_price_cents >= 0)
);

-- Postgres n'indexe pas automatiquement les FK : on les indexe pour les JOIN
CREATE INDEX IF NOT EXISTS idx_orders_customer_id    ON orders.orders (customer_id);
CREATE INDEX IF NOT EXISTS idx_order_items_order_id  ON orders.order_items (order_id);
