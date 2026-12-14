import os

import bcrypt
from alembic import op
from sqlalchemy import text

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

EMAIL = "client@market.example"
NAME = "Nadia Client"


def upgrade() -> None:
    password = os.environ.get("DEMO_USERS_PASSWORD")
    if not password:
        raise RuntimeError("DEMO_USERS_PASSWORD n'est pas défini (voir .env.example)")

    op.execute("ALTER TABLE auth.users ADD COLUMN name text")
    connection = op.get_bind()
    connection.execute(
        text("INSERT INTO auth.roles (name, description) VALUES ('customer', 'Client de la boutique') "
             "ON CONFLICT (name) DO NOTHING")
    )
    password_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    connection.execute(
        text("INSERT INTO auth.users (email, password_hash, name) VALUES (:email, :password_hash, :name) "
             "ON CONFLICT (email) DO NOTHING"),
        {"email": EMAIL, "password_hash": password_hash, "name": NAME},
    )
    connection.execute(
        text("INSERT INTO auth.user_roles (user_id, role_id) "
             "SELECT u.id, r.id FROM auth.users u, auth.roles r WHERE u.email = :email AND r.name = 'customer' "
             "ON CONFLICT DO NOTHING"),
        {"email": EMAIL},
    )


def downgrade() -> None:
    op.execute("DELETE FROM auth.user_roles WHERE role_id IN (SELECT id FROM auth.roles WHERE name = 'customer')")
    op.execute("DELETE FROM auth.roles WHERE name = 'customer'")
    op.execute("ALTER TABLE auth.users DROP COLUMN name")
