"""Prix en euros (NUMERIC) à la place des centimes (integer).

Revision ID: 0003
Revises: 0002
"""
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE orders.orders RENAME COLUMN total_cents TO total")
    op.execute("ALTER TABLE orders.orders ALTER COLUMN total TYPE numeric(10,2) USING total / 100.0")

    op.execute("ALTER TABLE orders.order_items RENAME COLUMN unit_price_cents TO unit_price")
    op.execute("ALTER TABLE orders.order_items ALTER COLUMN unit_price TYPE numeric(10,2) USING unit_price / 100.0")


def downgrade() -> None:
    op.execute("ALTER TABLE orders.orders ALTER COLUMN total TYPE integer USING round(total * 100)")
    op.execute("ALTER TABLE orders.orders RENAME COLUMN total TO total_cents")

    op.execute("ALTER TABLE orders.order_items ALTER COLUMN unit_price TYPE integer USING round(unit_price * 100)")
    op.execute("ALTER TABLE orders.order_items RENAME COLUMN unit_price TO unit_price_cents")
