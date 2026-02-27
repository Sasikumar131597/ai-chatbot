# models/support_models.py
"""Models for customer support and returns"""

from datetime import datetime, timezone
from typing import Optional

from sqlmodel import Field, SQLModel


class SupportTicket(SQLModel, table=True):
    __tablename__ = "support_tickets"

    id: str = Field(primary_key=True)
    user_id: str = Field(foreign_key="users.id")
    order_id: Optional[str] = None
    category: str  # DELIVERY, RETURN, PAYMENT, GENERAL
    status: str = "OPEN"  # OPEN, IN_PROGRESS, RESOLVED, CLOSED
    priority: str = "MEDIUM"  # LOW, MEDIUM, HIGH
    subject: str
    description: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    resolved_at: Optional[datetime] = None


class ReturnRequest(SQLModel, table=True):
    __tablename__ = "return_requests"

    id: str = Field(primary_key=True)
    order_id: str = Field(foreign_key="orders.id")
    product_id: str = Field(foreign_key="products.id")
    reason: str
    status: str = "PENDING"  # PENDING, APPROVED, REJECTED, COMPLETED
    refund_amount: float
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    approved_at: Optional[datetime] = None
