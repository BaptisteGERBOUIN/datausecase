"""Configuration lue depuis les variables d'environnement (.env)."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    service_name: str = "catalog-service"
    mongo_url: str = ""
    jwt_secret: str = ""
    orders_api_key: str = ""
    catalog_api_key: str = ""
    orders_url: str = "http://localhost:8001"
    http_timeout_seconds: float = 2.0


settings = Settings()
