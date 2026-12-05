"""Stock de démonstration des produits 6 à 20, rangés à Lyon.

Revision ID: 0005
Revises: 0004
"""
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        INSERT INTO inventory.stock (product_id, warehouse_id, quantity)
        SELECT product_id, 2, CASE WHEN product_id IN (8, 11) THEN 4 ELSE 8 END
        FROM generate_series(6, 20) AS product_id
        ON CONFLICT (product_id) DO NOTHING
    """)


def downgrade() -> None:
    op.execute("DELETE FROM inventory.stock WHERE product_id BETWEEN 6 AND 20")
