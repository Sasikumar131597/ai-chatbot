# models/product_models.py
from datetime import datetime, timezone
from typing import Optional

from sqlmodel import Field, SQLModel


class Product(SQLModel, table=True):
    __tablename__ = "products"

    id: str = Field(primary_key=True)
    name: str
    price: float
    stock: int = 0
    tags: Optional[str] = None
    description: Optional[str] = None
    image_url: Optional[str] = None
    category: Optional[str] = None
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )  # FIXED


class Inventory(SQLModel, table=True):
    __tablename__ = "inventory"

    product_id: str = Field(primary_key=True, foreign_key="products.id")
    warehouse_stock: int = 0
    store_mumbai: int = 0
    store_delhi: int = 0


class StockReservation(SQLModel, table=True):
    __tablename__ = "stock_reservations"

    id: str = Field(primary_key=True)
    product_id: str = Field(foreign_key="products.id")
    quantity: int
    session_id: str
    expires_at: datetime
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
