"""Configuration lue depuis les variables d'environnement (.env)."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    service_name: str = "payment-service"
    database_url: str = ""
    jwt_secret: str = ""
    orders_api_key: str = ""
    payment_limit_cents: int = 20000


settings = Settings()
