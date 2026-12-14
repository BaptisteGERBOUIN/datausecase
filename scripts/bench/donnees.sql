SELECT setseed(0.42);
INSERT INTO orders.customers (name, email)
SELECT 'Client ' || n, 'client' || n || '@bench.example' FROM generate_series(1, 10000) AS n;

INSERT INTO orders.orders (customer_id, status, total_cents, created_at, idempotency_key)
SELECT
    1 + floor(random() * 10000)::int,
    (ARRAY['payee','payee','payee','payee','payee','payee','livree','livree','paiement_echec','annulee'])[1 + floor(random() * 10)::int],
    990 + floor(random() * 30000)::int,
    timestamptz '2026-01-01' + (n::float / 1000000) * interval '348 days',
    'bench-' || n
FROM generate_series(1, 1000000) AS n;

INSERT INTO orders.order_items (order_id, product_id, quantity, unit_price_cents)
SELECT o.id, 1 + floor(random() * 200)::int, 1 + floor(random() * 3)::int, 990
FROM orders.orders o, generate_series(1, 2);

VACUUM ANALYZE;
