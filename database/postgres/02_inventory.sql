-- =====================================================================
-- Market — schéma "inventory" (service Stock)
-- Tables : warehouses, stock
-- Script idempotent : peut être relancé sans erreur.
-- =====================================================================

CREATE SCHEMA IF NOT EXISTS inventory;

CREATE TABLE IF NOT EXISTS inventory.warehouses (
    id             serial PRIMARY KEY,
    name           text    NOT NULL,
    capacity_units integer NOT NULL CHECK (capacity_units >= 0)
);

-- Stock (N lignes de stock -> 1 entrepôt)
-- ATTENTION : sur le schéma, seule product_id est marquée PK.
-- On suit le schéma à la lettre : 1 ligne de stock par produit.
-- Si un même produit doit être stocké dans PLUSIEURS entrepôts, il faudra
-- une clé primaire composite : PRIMARY KEY (product_id, warehouse_id).
CREATE TABLE IF NOT EXISTS inventory.stock (
    product_id   integer PRIMARY KEY,  -- réf. applicative -> MongoDB catalog.product_id (PAS de FK)
    warehouse_id integer NOT NULL REFERENCES inventory.warehouses (id),
    quantity     integer NOT NULL CHECK (quantity >= 0)
);

CREATE INDEX IF NOT EXISTS idx_stock_warehouse_id ON inventory.stock (warehouse_id);
