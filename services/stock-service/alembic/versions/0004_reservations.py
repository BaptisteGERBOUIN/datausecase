"""Tables des réservations de stock.

Revision ID: 0004
Revises: 0003
"""
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE inventory.reservations (
            order_id   integer PRIMARY KEY,
            status     text        NOT NULL CHECK (status IN ('reserved', 'released')),
            created_at timestamptz NOT NULL DEFAULT now()
        )
    """)
    op.execute("""
        CREATE TABLE inventory.reservation_items (
            order_id   integer NOT NULL REFERENCES inventory.reservations (order_id),
            product_id integer NOT NULL REFERENCES inventory.stock (product_id),
            quantity   integer NOT NULL CHECK (quantity > 0),
            PRIMARY KEY (order_id, product_id)
        )
    """)


def downgrade() -> None:
    op.execute("DROP TABLE inventory.reservation_items")
    op.execute("DROP TABLE inventory.reservations")
