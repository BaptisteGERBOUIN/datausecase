"""Montant en euros (NUMERIC) à la place des centimes (integer).

Revision ID: 0003
Revises: 0002
"""
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE payments.payments RENAME COLUMN amount_cents TO amount")
    op.execute("ALTER TABLE payments.payments ALTER COLUMN amount TYPE numeric(10,2) USING amount / 100.0")


def downgrade() -> None:
    op.execute("ALTER TABLE payments.payments ALTER COLUMN amount TYPE integer USING round(amount * 100)")
    op.execute("ALTER TABLE payments.payments RENAME COLUMN amount TO amount_cents")
