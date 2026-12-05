"""Configuration lue depuis les variables d'environnement (.env)."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    service_name: str = "auth-service"
    database_url: str = ""
    jwt_secret: str = ""
    jwt_expire_minutes: int = 15
    refresh_expire_days: int = 7


settings = Settings()
