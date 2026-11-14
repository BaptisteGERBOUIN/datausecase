-- =====================================================================
-- Market — schéma "payments" (service Paiement)
-- Tables : payments
-- Script idempotent : peut être relancé sans erreur.
-- =====================================================================

CREATE SCHEMA IF NOT EXISTS payments;

CREATE TABLE IF NOT EXISTS payments.payments (
    id           serial PRIMARY KEY,
    order_id     integer     NOT NULL,  -- réf. applicative -> orders.orders.id (PAS de FK : autre schéma/service)
    amount_cents integer     NOT NULL CHECK (amount_cents >= 0),
    status       text        NOT NULL,
    created_at   timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_payments_order_id ON payments.payments (order_id);
