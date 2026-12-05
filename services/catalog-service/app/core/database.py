from functools import lru_cache

from pymongo import MongoClient
from pymongo.collection import Collection

from app.core.config import settings


@lru_cache
def get_client() -> MongoClient:
    if not settings.mongo_url:
        raise RuntimeError("MONGO_URL n'est pas défini (voir .env.example)")
    return MongoClient(settings.mongo_url, serverSelectionTimeoutMS=3000)


def get_collection() -> Collection:
    return get_client().get_default_database()["catalog"]
