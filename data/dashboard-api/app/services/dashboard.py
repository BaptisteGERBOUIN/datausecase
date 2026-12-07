import logging
from datetime import datetime, timezone

from app.clients import lake, upstream
from app.core.config import settings
from app.services.stream_state import state

logger = logging.getLogger("dashboard")


def stock_section(token: str) -> dict | None:
    try:
        inventory = upstream.inventory(token)
        names = upstream.product_names(token)
    except upstream.UpstreamError as error:
        logger.warning("stock indisponible : %s", error)
        return None
    rows = [row for row in inventory if row["product_id"] in names]
    empty = sum(1 for row in rows if row["quantity"] == 0)
    low = [
        {**row, "name": names[row["product_id"]]} for row in rows if row["quantity"] <= settings.low_stock_threshold
    ]
    low.sort(key=lambda row: (row["quantity"], row["product_id"]))
    return {
        "products": len(rows),
        "out_of_stock_rate": round(100 * empty / len(rows), 1) if rows else 0.0,
        "low_stock": low,
    }


def summary(token: str) -> dict:
    today, hours = state.today(datetime.now(timezone.utc))
    return {"today": today, "orders_per_hour": hours, "stock": stock_section(token), "alerts": state.latest_alerts()}


def warehouse_status(percent: float) -> str:
    if percent > 90:
        return "alerte"
    return "saturation_proche" if percent >= 80 else "normal"


def logistics(token: str) -> dict:
    try:
        warehouses = []
        for row in upstream.warehouses(token):
            percent = round(100 * row["used_units"] / row["capacity_units"], 1)
            warehouses.append(
                {
                    "id": row["id"], "name": row["name"], "capacity_units": row["capacity_units"],
                    "used_units": row["used_units"], "fill_percent": percent, "status": warehouse_status(percent),
                }
            )
    except upstream.UpstreamError as error:
        logger.warning("entrepôts indisponibles : %s", error)
        warehouses = None
    return {"warehouses": warehouses, "lake": lake.logistics(), "alerts": state.latest_alerts(("warehouse_full",))}
