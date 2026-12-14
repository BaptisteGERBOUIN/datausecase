"""Configuration lue depuis les variables d'environnement (.env)."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    service_name: str = "orders-service"
    database_url: str = ""
    jwt_secret: str = ""
    orders_api_key: str = ""
    catalog_api_key: str = ""
    auth_url: str = "http://localhost:8005"
    catalog_url: str = "http://localhost:8004"
    stock_url: str = "http://localhost:8002"
    payment_url: str = "http://localhost:8003"
    http_timeout_seconds: float = 2.0
    kafka_bootstrap_servers: str = ""


settings = Settings()
