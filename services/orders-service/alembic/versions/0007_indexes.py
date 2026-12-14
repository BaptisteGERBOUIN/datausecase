from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE INDEX idx_orders_created ON orders.orders (created_at DESC, id DESC)")
    op.execute("CREATE INDEX idx_orders_status_created ON orders.orders (status, created_at DESC, id DESC)")
    op.execute("CREATE INDEX idx_orders_customer_created ON orders.orders (customer_id, created_at DESC, id DESC)")
    op.execute("DROP INDEX orders.idx_orders_customer_id")
    op.execute("CREATE INDEX idx_order_items_product ON orders.order_items (product_id, order_id)")


def downgrade() -> None:
    op.execute("DROP INDEX orders.idx_order_items_product")
    op.execute("CREATE INDEX idx_orders_customer_id ON orders.orders (customer_id)")
    op.execute("DROP INDEX orders.idx_orders_customer_created")
    op.execute("DROP INDEX orders.idx_orders_status_created")
    op.execute("DROP INDEX orders.idx_orders_created")
