import logging
from datetime import datetime, timezone

from deltalake import DeltaTable

from app.core.config import settings

logger = logging.getLogger("lake")


def storage_options() -> dict:
    return {
        "AWS_ENDPOINT_URL": settings.minio_endpoint,
        "AWS_ACCESS_KEY_ID": settings.analyst_access_key,
        "AWS_SECRET_ACCESS_KEY": settings.analyst_secret_key,
        "AWS_REGION": "us-east-1",
        "AWS_ALLOW_HTTP": "true",
    }


def table(zone: str, name: str) -> DeltaTable:
    return DeltaTable(f"s3://lake/{zone}/{name}", storage_options=storage_options())


def logistics() -> dict | None:
    if not settings.minio_endpoint:
        return None
    try:
        fill = table("consumption", "warehouse_fill")
        movements = table("curated", "warehouse_movements").to_pyarrow_table().to_pylist()
        updated = datetime.fromtimestamp(fill.history(1)[0]["timestamp"] / 1000, timezone.utc)
        movements.sort(key=lambda row: (str(row["event_date"]), row["warehouse_id"]), reverse=True)
        return {
            "updated_at": updated,
            "warehouse_fill": sorted(fill.to_pyarrow_table().to_pylist(), key=lambda row: row["warehouse_id"]),
            "movements": movements[:14],
        }
    except Exception:
        logger.exception("Data Lake illisible")
        return None
