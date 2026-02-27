# models/loyalty_models.py
"""Models for loyalty, coupons, and promotions"""

from datetime import date, datetime, timezone
from typing import Optional

from sqlmodel import Field, SQLModel


class LoyaltyAccount(SQLModel, table=True):
    __tablename__ = "loyalty_accounts"

    user_id: str = Field(primary_key=True, foreign_key="users.id")
    points: int = 0
    tier: str = "Silver"  # Silver, Gold, Platinum


class LoyaltyTransaction(SQLModel, table=True):
    __tablename__ = "loyalty_transactions"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: str = Field(foreign_key="users.id")
    order_id: Optional[str] = None
    points: int  # Positive for earn, negative for burn
    transaction_type: str  # EARN, BURN, EXPIRED
    description: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class Coupon(SQLModel, table=True):
    __tablename__ = "coupons"

    code: str = Field(primary_key=True)
    discount_type: str  # PERCENTAGE or FIXED
    discount_value: float
    min_cart_value: float = 0
    max_discount: Optional[float] = None
    expiry_date: date
    usage_limit: int = 1000
    usage_count: int = 0


class CouponUsage(SQLModel, table=True):
    __tablename__ = "coupon_usage"

    id: Optional[int] = Field(default=None, primary_key=True)
    coupon_code: str = Field(foreign_key="coupons.code")
    user_id: str = Field(foreign_key="users.id")
    order_id: str
    discount_applied: float
    used_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class Promotion(SQLModel, table=True):
    __tablename__ = "promotions"

    id: str = Field(primary_key=True)
    name: str
    description: str
    promotion_type: str  # BOGO, BUNDLE, SEASONAL
    rules: str  # JSON string with promotion rules
    start_date: date
    end_date: date
    active: bool = True
