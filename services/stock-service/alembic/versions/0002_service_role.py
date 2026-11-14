"""Rôle PostgreSQL du service : inventory_svc, limité au schéma inventory.

Pourquoi ici ? Chaque service possède son schéma ET le rôle qui y accède :
le service est autonome, pas besoin d'un script central lancé après tous les autres.
(Même contenu que la partie « inventory » de data/postgres/05_roles.sql,
qui reste disponible pour une installation manuelle via pgAdmin.)

Le rôle peut lire/écrire les DONNÉES de son schéma, mais ne peut ni créer,
ni modifier, ni supprimer de table (seul le compte admin des migrations le peut).

Le mot de passe est lu dans la variable d'environnement INVENTORY_SVC_PASSWORD (.env),
jamais écrit dans le code.

Revision ID: 0002
Revises: 0001
"""
import os

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

SCHEMA = "inventory"
ROLE = "inventory_svc"
PASSWORD_ENV = "INVENTORY_SVC_PASSWORD"


def upgrade() -> None:
    password = os.environ.get(PASSWORD_ENV)
    if not password:
        raise RuntimeError(f"{PASSWORD_ENV} n'est pas défini (voir .env.example)")

    # 1) Créer le rôle s'il n'existe pas encore.
    #    Un rôle est GLOBAL au serveur PostgreSQL (pas rangé dans un schéma),
    #    d'où le test d'existence : la migration reste rejouable sans erreur.
    op.execute(f"""
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{ROLE}') THEN
                CREATE ROLE {ROLE} LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE;
            END IF;
        END
        $$;
    """)

    # 2) Droits : ce rôle, et lui seul, accède au schéma.
    op.execute(f"REVOKE ALL ON SCHEMA {SCHEMA} FROM PUBLIC")
    op.execute(f"GRANT USAGE ON SCHEMA {SCHEMA} TO {ROLE}")
    op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA {SCHEMA} TO {ROLE}")
    op.execute(f"GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA {SCHEMA} TO {ROLE}")

    # 3) Tables créées par les PROCHAINES migrations : droits donnés automatiquement.
    op.execute(f"ALTER DEFAULT PRIVILEGES IN SCHEMA {SCHEMA} "
               f"GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO {ROLE}")
    op.execute(f"ALTER DEFAULT PRIVILEGES IN SCHEMA {SCHEMA} "
               f"GRANT USAGE, SELECT ON SEQUENCES TO {ROLE}")

    # 4) Mot de passe. PostgreSQL n'accepte pas de paramètre (?) dans ALTER ROLE :
    #    on écrit donc la valeur en texte, en doublant les apostrophes (échappement SQL).
    #    exec_driver_sql envoie la requête telle quelle (pas d'interprétation des ":").
    escaped = password.replace("'", "''")
    op.get_bind().exec_driver_sql(f"ALTER ROLE {ROLE} PASSWORD '{escaped}'")


def downgrade() -> None:
    # Retire tous les droits du rôle dans cette base, puis supprime le rôle.
    op.execute(f"DROP OWNED BY {ROLE}")
    op.execute(f"DROP ROLE IF EXISTS {ROLE}")
