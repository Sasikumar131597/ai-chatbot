# models/order_models.py
from datetime import datetime, timezone
from typing import Optional

from sqlmodel import Field, SQLModel


class Order(SQLModel, table=True):
    __tablename__ = "orders"

    id: str = Field(primary_key=True)
    user_id: str = Field(foreign_key="users.id")
    status: str = "CONFIRMED"
    total_amount: float
    payment_txn_id: Optional[str] = None
    delivery_address: Optional[str] = None
    delivery_slot: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class OrderItem(SQLModel, table=True):
    __tablename__ = "order_items"

    id: Optional[int] = Field(default=None, primary_key=True)
    order_id: str = Field(foreign_key="orders.id")
    product_id: str = Field(foreign_key="products.id")
    quantity: int = 1
    price: float


class Transaction(SQLModel, table=True):
    __tablename__ = "transactions"

    id: str = Field(primary_key=True)
    order_id: str = Field(foreign_key="orders.id")
    amount: float
    status: str = "PENDING"  # PENDING, SUCCESS, FAILED
    method: Optional[str] = None  # CARD, UPI, WALLET
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class PaymentMethod(SQLModel, table=True):
    __tablename__ = "payment_methods"

    id: str = Field(primary_key=True)
    user_id: str = Field(foreign_key="users.id")
    method_type: str  # CARD, UPI, WALLET
    last_four: Optional[str] = None  # Last 4 digits of card
    provider: Optional[str] = None  # Visa, Mastercard, GPay, etc.
    is_default: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class Refund(SQLModel, table=True):
    __tablename__ = "refunds"

    id: str = Field(primary_key=True)
    transaction_id: str = Field(foreign_key="transactions.id")
    amount: float
    status: str = "PENDING"  # PENDING, PROCESSED, FAILED
    reason: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    processed_at: Optional[datetime] = None
