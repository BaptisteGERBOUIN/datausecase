"""Tables du schéma inventory, vues par SQLAlchemy (= les "entity" en Java).

Ces classes DÉCRIVENT des tables qui existent déjà : elles sont créées par
les migrations Alembic (alembic/sql/02_inventory.sql), pas par ce code.
Si on change une colonne, il faut une nouvelle migration ET mettre à jour ce fichier.
"""
from sqlalchemy import ForeignKey
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

SCHEMA = "inventory"


class Base(DeclarativeBase):
    """Classe mère de tous les modèles du service."""


class Warehouse(Base):
    __tablename__ = "warehouses"
    __table_args__ = {"schema": SCHEMA}

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    capacity_units: Mapped[int]


class Stock(Base):
    __tablename__ = "stock"
    __table_args__ = {"schema": SCHEMA}

    # Un produit = une ligne = un seul entrepôt
    product_id: Mapped[int] = mapped_column(primary_key=True)
    warehouse_id: Mapped[int] = mapped_column(ForeignKey(f"{SCHEMA}.warehouses.id"))
    quantity: Mapped[int]


class Reservation(Base):
    __tablename__ = "reservations"
    __table_args__ = {"schema": SCHEMA}

    order_id: Mapped[int] = mapped_column(primary_key=True)
    status: Mapped[str]


class ReservationItem(Base):
    __tablename__ = "reservation_items"
    __table_args__ = {"schema": SCHEMA}

    order_id: Mapped[int] = mapped_column(ForeignKey(f"{SCHEMA}.reservations.order_id"), primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey(f"{SCHEMA}.stock.product_id"), primary_key=True)
    quantity: Mapped[int]
