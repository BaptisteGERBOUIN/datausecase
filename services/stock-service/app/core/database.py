"""Connexion à PostgreSQL (plomberie commune à tous les repositories).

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
    # pool_pre_ping : teste la connexion avant de s'en servir
    # (utile si PostgreSQL a redémarré entre deux requêtes)
    return create_engine(settings.database_url, pool_pre_ping=True)


def get_session() -> Iterator[Session]:
    session = sessionmaker(bind=get_engine())()
    try:
        yield session          # la route utilise la session...
    finally:
        session.close()        # ...puis on rend la connexion au pool, même en cas d'erreur
