from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE orders.customers ADD COLUMN user_id integer UNIQUE")
    op.execute("ALTER TABLE orders.customers DROP CONSTRAINT customers_email_key")


def downgrade() -> None:
    op.execute("ALTER TABLE orders.customers ADD CONSTRAINT customers_email_key UNIQUE (email)")
    op.execute("ALTER TABLE orders.customers DROP COLUMN user_id")
