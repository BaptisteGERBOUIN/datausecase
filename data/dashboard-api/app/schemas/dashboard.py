from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel


class Today(BaseModel):
    orders: int
    paid: int
    cancelled: int
    revenue_cents: int
    average_basket_cents: int


class Hour(BaseModel):
    hour: int
    orders: int


class LowStock(BaseModel):
    product_id: int
    name: str
    quantity: int
    warehouse_id: int


class Stock(BaseModel):
    products: int
    out_of_stock_rate: float
    low_stock: list[LowStock]


class Alert(BaseModel):
    alert_id: str
    type: str
    severity: Literal["low", "medium", "high"]
    entity: str
    message: str
    value: float
    window_start: datetime
    window_end: datetime


class Summary(BaseModel):
    today: Today
    orders_per_hour: list[Hour]
    stock: Stock | None
    alerts: list[Alert]


class Warehouse(BaseModel):
    id: int
    name: str
    capacity_units: int
    used_units: int
    fill_percent: float
    status: Literal["normal", "saturation_proche", "alerte"]


class Movement(BaseModel):
    event_date: date
    warehouse_id: int
    units_in: int
    units_out: int


class Lake(BaseModel):
    updated_at: datetime
    warehouse_fill: list[dict]
    movements: list[Movement]


class Logistics(BaseModel):
    warehouses: list[Warehouse] | None
    lake: Lake | None
    alerts: list[Alert]


class Component(BaseModel):
    name: str
    status: Literal["ok", "degrade", "panne", "inconnu"]
    p95_ms: float | None = None
    error_rate: float | None = None
    throughput: float | None = None
    detail: str
