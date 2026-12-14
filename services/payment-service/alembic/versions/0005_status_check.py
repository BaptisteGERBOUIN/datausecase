from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE payments.payments ADD CONSTRAINT payments_status_check CHECK (status IN ('accepted', 'refused'))"
    )
    op.execute("DROP INDEX payments.idx_payments_order_id")


def downgrade() -> None:
    op.execute("CREATE INDEX idx_payments_order_id ON payments.payments (order_id)")
    op.execute("ALTER TABLE payments.payments DROP CONSTRAINT payments_status_check")
