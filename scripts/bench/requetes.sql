\pset pager off
\set q1 'SELECT * FROM orders.orders ORDER BY created_at DESC, id DESC LIMIT 20'
\set q2 'SELECT * FROM orders.orders WHERE status = \'paiement_echec\' ORDER BY created_at DESC, id DESC LIMIT 20'
\set q3 'SELECT * FROM orders.orders WHERE customer_id = 4242 ORDER BY created_at DESC, id DESC LIMIT 20'
\set q4 'SELECT * FROM orders.order_items WHERE product_id = 57 ORDER BY order_id DESC LIMIT 20'
\set q5 'SELECT date_trunc(\'day\', created_at), count(*), sum(total_cents) FROM orders.orders WHERE created_at >= \'2026-11-01\' AND created_at < \'2026-12-01\' AND status IN (\'payee\', \'livree\') GROUP BY 1'
\set q6 'SELECT * FROM orders.orders WHERE id = 500000'

\o /dev/null
:q1;
:q2;
:q3;
:q4;
:q5;
:q6;
\o
\echo '=== Q1 : 20 dernières commandes'
EXPLAIN (ANALYZE, BUFFERS) :q1;
\echo '=== Q2 : 20 derniers paiements en échec'
EXPLAIN (ANALYZE, BUFFERS) :q2;
\echo '=== Q3 : commandes d''un client'
EXPLAIN (ANALYZE, BUFFERS) :q3;
\echo '=== Q4 : dernières lignes d''un produit'
EXPLAIN (ANALYZE, BUFFERS) :q4;
\echo '=== Q5 : ventes d''un mois'
EXPLAIN (ANALYZE, BUFFERS) :q5;
\echo '=== Q6 : une commande par son numéro'
EXPLAIN (ANALYZE, BUFFERS) :q6;
