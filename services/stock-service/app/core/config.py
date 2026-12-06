"""Configuration lue depuis les variables d'environnement (.env)."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    service_name: str = "stock-service"
    database_url: str = ""
    jwt_secret: str = ""
    orders_api_key: str = ""


settings = Settings()
