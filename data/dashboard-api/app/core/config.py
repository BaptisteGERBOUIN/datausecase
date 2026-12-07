from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    service_name: str = "dashboard-api"
    jwt_secret: str = ""
    kafka_bootstrap_servers: str = ""
    stock_url: str = "http://localhost:8002"
    catalog_url: str = "http://localhost:8004"
    prometheus_url: str = "http://localhost:9090"
    minio_endpoint: str = ""
    analyst_access_key: str = ""
    analyst_secret_key: str = ""
    timezone: str = "Europe/Paris"
    low_stock_threshold: int = 3
    http_timeout_seconds: float = 3.0


settings = Settings()
