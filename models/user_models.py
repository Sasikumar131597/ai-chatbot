# models/user_models.py
from datetime import datetime, timezone
from typing import Optional

from sqlmodel import Field, SQLModel


class User(SQLModel, table=True):
    __tablename__ = "users"

    id: str = Field(primary_key=True)
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    loyalty_points: int = 200
    loyalty_tier: str = "Silver"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class Session(SQLModel, table=True):
    __tablename__ = "sessions"

    id: str = Field(primary_key=True)
    user_id: str = Field(foreign_key="users.id")
    channel: Optional[str] = None
    state: str = "GREETING"
    cart: Optional[str] = None  # JSON string
    last_activity: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
