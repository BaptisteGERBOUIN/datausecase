\set client random(1, 10000)
\set produit random(1, 200)
BEGIN;
INSERT INTO orders.orders (customer_id, status, total_cents) VALUES (:client, 'payee', 990) RETURNING id \gset
INSERT INTO orders.order_items (order_id, product_id, quantity, unit_price_cents) VALUES (:id, :produit, 1, 990);
COMMIT;
