"""Connexion à PostgreSQL.

- get_engine() : crée UNE fois le "moteur" SQLAlchemy (un pool de connexions réutilisées).
- get_session() : donne une session par requête HTTP, puis la ferme quoi qu'il arrive.
  FastAPI l'injecte dans les routes avec Depends(get_session).

Le moteur est créé à la PREMIÈRE utilisation (pas à l'import du fichier) :
les tests qui ne touchent pas la base (ex. /health) tournent sans DATABASE_URL.
"""
from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings


@lru_cache  # mémorise le résultat : le moteur n'est créé qu'une fois
def get_engine() -> Engine:
    if not settings.database_url:
        raise RuntimeError("DATABASE_URL n'est pas défini (voir .env.example)")
    return create_engine(settings.database_url, pool_pre_ping=True)


def get_session() -> Iterator[Session]:
    session = sessionmaker(bind=get_engine())()
    try:
        yield session          #on prete la session à la route
    finally:
        session.close()        # on rend la session / connexion au pool même en cas d'erreur
