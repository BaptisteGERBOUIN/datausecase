\set client random(1, 10000)
SELECT * FROM orders.orders WHERE customer_id = :client ORDER BY created_at DESC, id DESC LIMIT 20;
SELECT * FROM orders.orders ORDER BY created_at DESC, id DESC LIMIT 20;
