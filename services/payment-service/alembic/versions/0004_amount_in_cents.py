"""Retour au montant en centimes et un seul paiement par commande.

Revision ID: 0004
Revises: 0003
"""
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE payments.payments ALTER COLUMN amount TYPE integer USING round(amount * 100)")
    op.execute("ALTER TABLE payments.payments RENAME COLUMN amount TO amount_cents")
    op.execute("ALTER TABLE payments.payments ADD CONSTRAINT payments_order_id_unique UNIQUE (order_id)")


def downgrade() -> None:
    op.execute("ALTER TABLE payments.payments DROP CONSTRAINT payments_order_id_unique")
    op.execute("ALTER TABLE payments.payments RENAME COLUMN amount_cents TO amount")
    op.execute("ALTER TABLE payments.payments ALTER COLUMN amount TYPE numeric(10,2) USING amount / 100.0")
