# models/fulfillment_models.py
"""Models for order fulfillment and shipping"""

from datetime import date, datetime, time, timezone
from typing import Optional

from sqlmodel import Field, SQLModel


class DeliverySlot(SQLModel, table=True):
    __tablename__ = "delivery_slots"

    id: Optional[int] = Field(default=None, primary_key=True)
    pincode: str
    date: date
    slot: str  # "10:00-12:00", "14:00-16:00", etc.
    capacity: int = 10
    booked: int = 0


class StorePickup(SQLModel, table=True):
    __tablename__ = "store_pickups"

    id: Optional[int] = Field(default=None, primary_key=True)
    order_id: str = Field(foreign_key="orders.id")
    store_id: str
    pickup_code: str
    status: str = "READY"  # READY, COLLECTED
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class Shipment(SQLModel, table=True):
    __tablename__ = "shipments"

    id: Optional[int] = Field(default=None, primary_key=True)
    order_id: str = Field(foreign_key="orders.id")
    tracking_number: str
    carrier: str  # BlueDart, DTDC, etc.
    status: str = "PENDING"  # PENDING, SHIPPED, IN_TRANSIT, DELIVERED
    label_url: Optional[str] = None
    estimated_delivery: Optional[date] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    shipped_at: Optional[datetime] = None
    delivered_at: Optional[datetime] = None
