"""Les cinq rôles et les utilisateurs de démonstration.

Le mot de passe de test est lu dans DEMO_USERS_PASSWORD (.env) ; seule son empreinte est enregistrée.

Revision ID: 0003
Revises: 0002
"""
import os

import bcrypt
from alembic import op
from sqlalchemy import text

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

ROLES = [
    ("admin", "Responsable de la plateforme"),
    ("catalog_manager", "Équipe catalogue"),
    ("analyst", "Équipe BI et marketing"),
    ("logistics", "Équipe logistique"),
    ("service_account", "Compte technique d'un service"),
]

USERS = [
    ("admin@market.example", "admin"),
    ("camille.catalogue@market.example", "catalog_manager"),
    ("lea.analyste@market.example", "analyst"),
    ("louis.logistique@market.example", "logistics"),
]


def upgrade() -> None:
    password = os.environ.get("DEMO_USERS_PASSWORD")
    if not password:
        raise RuntimeError("DEMO_USERS_PASSWORD n'est pas défini (voir .env.example)")

    connection = op.get_bind()
    for name, description in ROLES:
        connection.execute(
            text("INSERT INTO auth.roles (name, description) VALUES (:name, :description) "
                 "ON CONFLICT (name) DO NOTHING"),
            {"name": name, "description": description},
        )

    for email, role in USERS:
        password_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
        connection.execute(
            text("INSERT INTO auth.users (email, password_hash) VALUES (:email, :password_hash) "
                 "ON CONFLICT (email) DO NOTHING"),
            {"email": email, "password_hash": password_hash},
        )
        connection.execute(
            text("INSERT INTO auth.user_roles (user_id, role_id) "
                 "SELECT u.id, r.id FROM auth.users u, auth.roles r WHERE u.email = :email AND r.name = :role "
                 "ON CONFLICT DO NOTHING"),
            {"email": email, "role": role},
        )


def downgrade() -> None:
    connection = op.get_bind()
    for email, _ in USERS:
        connection.execute(
            text("DELETE FROM auth.user_roles WHERE user_id IN (SELECT id FROM auth.users WHERE email = :email)"),
            {"email": email},
        )
        connection.execute(text("DELETE FROM auth.users WHERE email = :email"), {"email": email})
    for name, _ in ROLES:
        connection.execute(text("DELETE FROM auth.roles WHERE name = :name"), {"name": name})
