"""Idempotence et motif d'échec des commandes, clients de démonstration.

Revision ID: 0005
Revises: 0004
"""
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

CUSTOMERS = [
    ("Alice Durand", "alice.durand@example.com"),
    ("Karim Benali", "karim.benali@example.com"),
    ("Chloé Petit", "chloe.petit@example.com"),
    ("Hugo Moreau", "hugo.moreau@example.com"),
    ("Inès Robert", "ines.robert@example.com"),
]


def upgrade() -> None:
    op.execute("ALTER TABLE orders.orders ADD COLUMN idempotency_key text UNIQUE")
    op.execute("ALTER TABLE orders.orders ADD COLUMN failure_reason text")
    op.execute(
        "ALTER TABLE orders.orders ADD CONSTRAINT orders_status_check CHECK (status IN "
        "('en_attente', 'payee', 'en_preparation', 'livree', 'paiement_echec', 'annulee', "
        "'compensation_en_attente'))"
    )
    values = ", ".join(f"('{name}', '{email}')" for name, email in CUSTOMERS)
    op.execute(f"INSERT INTO orders.customers (name, email) VALUES {values} ON CONFLICT (email) DO NOTHING")


def downgrade() -> None:
    emails = ", ".join(f"'{email}'" for _, email in CUSTOMERS)
    op.execute(f"DELETE FROM orders.customers WHERE email IN ({emails})")
    op.execute("ALTER TABLE orders.orders DROP CONSTRAINT orders_status_check")
    op.execute("ALTER TABLE orders.orders DROP COLUMN failure_reason")
    op.execute("ALTER TABLE orders.orders DROP COLUMN idempotency_key")
