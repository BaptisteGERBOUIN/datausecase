"""Migrations Alembic du schéma inventory.

Les migrations tournent avec le compte ADMINISTRATEUR (MIGRATION_DATABASE_URL) :
le rôle inventory_svc utilisé par le service à l'exécution n'a volontairement aucun droit DDL.
La table de suivi alembic_version est rangée dans le schéma inventory.
"""
import os
from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, text

SCHEMA = "inventory"

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)


def database_url() -> str:
    url = os.environ.get("MIGRATION_DATABASE_URL")
    if not url:
        raise RuntimeError("MIGRATION_DATABASE_URL n'est pas défini (voir .env.example)")
    return url


def run_migrations_offline() -> None:
    context.configure(url=database_url(), literal_binds=True, version_table_schema=SCHEMA)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = create_engine(database_url())
    with engine.connect() as connection:
        # Le schéma doit exister avant qu'Alembic y crée sa table alembic_version.
        connection.execute(text(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}"))
        connection.commit()
        context.configure(connection=connection, version_table_schema=SCHEMA)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
