# tools/loyalty_tools.py
"""
Loyalty Agent Tools - Points, coupons, and promotions management
5 tools total
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from datetime import date, datetime, timezone
from typing import Dict, List, Optional

from sqlmodel import select

from database import db
from models import Coupon, CouponUsage, LoyaltyAccount, LoyaltyTransaction, Promotion


# Tool 6.1: Get Loyalty Points
def get_loyalty_points(user_id: str) -> Dict:
    """
    Fetch current loyalty points balance and tier

    Args:
        user_id: Customer ID

    Returns:
        Dict with points, tier, and tier benefits
    """
    loyalty = db.get_by_id(LoyaltyAccount, user_id)

    if not loyalty:
        # Create default loyalty account if doesn't exist
        loyalty = LoyaltyAccount(user_id=user_id, points=0, tier="Silver")
        db.add(loyalty)

    # Define tier thresholds
    tier_info = {
        "Silver": {
            "min_points": 0,
            "max_points": 499,
            "next_tier": "Gold",
            "benefits": "Basic rewards",
        },
        "Gold": {
            "min_points": 500,
            "max_points": 1999,
            "next_tier": "Platinum",
            "benefits": "Priority support + Extra discounts",
        },
        "Platinum": {
            "min_points": 2000,
            "max_points": float("inf"),
            "next_tier": None,
            "benefits": "VIP treatment + Free shipping",
        },
    }

    current_tier_info = tier_info.get(loyalty.tier, tier_info["Silver"])

    return {
        "user_id": user_id,
        "points": loyalty.points,
        "tier": loyalty.tier,
        "benefits": current_tier_info["benefits"],
        "next_tier": current_tier_info["next_tier"],
        "points_to_next_tier": max(
            0, current_tier_info["max_points"] - loyalty.points + 1
        )
        if current_tier_info["next_tier"]
        else 0,
    }


# Tool 6.2: Apply Loyalty Points
def apply_loyalty_points(user_id: str, points: int, order_id: str) -> Dict:
    """
    Deduct loyalty points for discount (1 point = ₹1)

    Args:
        user_id: Customer ID
        points: Number of points to redeem
        order_id: Order ID for tracking

    Returns:
        Dict with discount amount and remaining points
    """
    loyalty = db.get_by_id(LoyaltyAccount, user_id)

    if not loyalty:
        return {"success": False, "error": "Loyalty account not found"}

    if loyalty.points < points:
        return {
            "success": False,
            "error": f"Insufficient points. Available: {loyalty.points}, Requested: {points}",
        }

    # Deduct points
    loyalty.points -= points
    db.update(loyalty)

    # Log transaction
    transaction = LoyaltyTransaction(
        user_id=user_id,
        order_id=order_id,
        points=-points,  # Negative for burn
        transaction_type="BURN",
        description=f"Redeemed {points} points for order {order_id}",
    )
    db.add(transaction)

    return {
        "success": True,
        "points_redeemed": points,
        "discount_amount": points,  # 1 point = ₹1
        "remaining_points": loyalty.points,
        "message": f"₹{points} discount applied",
    }


# Tool 6.3: Validate Coupon
def validate_coupon(coupon_code: str, user_id: str, cart_total: float) -> Dict:
    """
    Check if coupon is valid and applicable

    Args:
        coupon_code: Coupon code (e.g., "WELCOME10")
        user_id: Customer ID
        cart_total: Total cart value

    Returns:
        Dict with validation result and discount details
    """
    coupon = db.get_by_id(Coupon, coupon_code.upper())

    if not coupon:
        return {"valid": False, "error": "Invalid coupon code"}

    # Check expiry
    if coupon.expiry_date < date.today():
        return {"valid": False, "error": "Coupon has expired"}

    # Check usage limit
    if coupon.usage_count >= coupon.usage_limit:
        return {"valid": False, "error": "Coupon usage limit reached"}

    # Check minimum cart value
    if cart_total < coupon.min_cart_value:
        return {
            "valid": False,
            "error": f"Minimum cart value ₹{coupon.min_cart_value} required. Current: ₹{cart_total}",
        }

    # Check if user already used this coupon
    with db.get_session() as session:
        statement = select(CouponUsage).where(
            CouponUsage.coupon_code == coupon_code.upper(),
            CouponUsage.user_id == user_id,
        )
        existing_usage = session.exec(statement).first()

        if existing_usage:
            return {"valid": False, "error": "You have already used this coupon"}

    # Calculate discount
    if coupon.discount_type == "PERCENTAGE":
        discount = (cart_total * coupon.discount_value) / 100
        if coupon.max_discount:
            discount = min(discount, coupon.max_discount)
    else:  # FIXED
        discount = coupon.discount_value

    return {
        "valid": True,
        "coupon_code": coupon_code.upper(),
        "discount_type": coupon.discount_type,
        "discount_value": coupon.discount_value,
        "discount_amount": round(discount, 2),
        "final_amount": round(cart_total - discount, 2),
        "message": f"Coupon applied! You save ₹{round(discount, 2)}",
    }


# Tool 6.4: Apply Coupon
def apply_coupon(
    coupon_code: str, user_id: str, order_id: str, discount_applied: float
) -> Dict:
    """
    Mark coupon as used and record usage

    Args:
        coupon_code: Coupon code
        user_id: Customer ID
        order_id: Order ID
        discount_applied: Actual discount amount

    Returns:
        Dict with success status
    """
    coupon = db.get_by_id(Coupon, coupon_code.upper())

    if not coupon:
        return {"success": False, "error": "Invalid coupon"}

    # Increment usage count
    coupon.usage_count += 1
    db.update(coupon)

    # Record usage
    usage = CouponUsage(
        coupon_code=coupon_code.upper(),
        user_id=user_id,
        order_id=order_id,
        discount_applied=discount_applied,
    )
    db.add(usage)

    return {
        "success": True,
        "coupon_code": coupon_code.upper(),
        "discount_applied": discount_applied,
        "message": "Coupon applied successfully",
    }


# Tool 6.5: Get Active Promotions
def get_active_promotions(category: Optional[str] = None) -> List[Dict]:
    """
    Get currently running promotions

    Args:
        category: Optional category filter (e.g., "shirt")

    Returns:
        List of active promotions
    """
    today = date.today()

    with db.get_session() as session:
        statement = select(Promotion).where(
            Promotion.active == True,
            Promotion.start_date <= today,
            Promotion.end_date >= today,
        )

        promotions = session.exec(statement).all()

        result = []
        for promo in promotions:
            promo_dict = {
                "id": promo.id,
                "name": promo.name,
                "description": promo.description,
                "type": promo.promotion_type,
                "start_date": promo.start_date.isoformat(),
                "end_date": promo.end_date.isoformat(),
                "days_remaining": (promo.end_date - today).days,
            }

            # Filter by category if specified
            if category:
                # Simple check if category mentioned in rules (in real app, parse JSON)
                if category.lower() in promo.rules.lower():
                    result.append(promo_dict)
            else:
                result.append(promo_dict)

        return result
