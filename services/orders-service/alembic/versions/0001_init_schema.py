"""Création du schéma orders à partir de alembic/sql/01_orders.sql.

Le script SQL reste la source de vérité (idempotent, relu par l'équipe) :
cette migration se contente de l'exécuter. Les évolutions suivantes
(ex. table d'idempotence pour la Saga) passeront par de nouvelles migrations.

Revision ID: 0001
Revises:
"""
from pathlib import Path

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

SQL_FILE = Path(__file__).resolve().parents[1] / "sql" / "01_orders.sql"


def upgrade() -> None:
    op.execute(SQL_FILE.read_text(encoding="utf-8"))


def downgrade() -> None:
    # On garde le schéma : il contient la table alembic_version.
    op.execute("DROP TABLE IF EXISTS orders.order_items")
    op.execute("DROP TABLE IF EXISTS orders.orders")
    op.execute("DROP TABLE IF EXISTS orders.customers")
