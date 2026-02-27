# tools/session_tools.py
"""
Session Agent Tools - Session management and cart operations
5 tools total
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import json
import uuid
from datetime import datetime, timezone
from typing import Dict, List, Optional

from sqlmodel import select

from database import db
from models import Product, Session, User


# Tool 8.1: Create Session
def create_session(user_id: str, channel: Optional[str] = "web") -> Dict:
    """
    Initialize user session

    Args:
        user_id: Customer ID
        channel: web, mobile, whatsapp, etc.

    Returns:
        Dict with session details
    """
    session_id = f"sess_{uuid.uuid4().hex[:12]}"

    session = Session(
        id=session_id,
        user_id=user_id,
        channel=channel,
        state="GREETING",
        cart=json.dumps([]),  # Empty cart
    )
    db.add(session)

    # Get user info
    user = db.get_by_id(User, user_id)

    return {
        "success": True,
        "session_id": session_id,
        "user_id": user_id,
        "user_name": user.name if user else "Guest",
        "channel": channel,
        "state": "GREETING",
        "message": f"Session created for {user.name if user else 'Guest'}",
    }


# Tool 8.2: Get Session
def get_session(session_id: str) -> Dict:
    """
    Retrieve session context

    Args:
        session_id: Session ID

    Returns:
        Dict with session data
    """
    session = db.get_by_id(Session, session_id)

    if not session:
        return {"found": False, "error": "Session not found"}

    # Parse cart
    cart_items = json.loads(session.cart) if session.cart else []

    return {
        "found": True,
        "session_id": session_id,
        "user_id": session.user_id,
        "channel": session.channel,
        "state": session.state,
        "cart": cart_items,
        "cart_count": len(cart_items),
        "last_activity": session.last_activity.isoformat(),
    }


# Tool 8.3: Update Session State
def update_session_state(session_id: str, state: str) -> Dict:
    """
    Track conversation flow

    Args:
        session_id: Session ID
        state: GREETING, BROWSING, CHECKOUT, COMPLETED, etc.

    Returns:
        Dict with updated state
    """
    session = db.get_by_id(Session, session_id)

    if not session:
        return {"success": False, "error": "Session not found"}

    session.state = state
    session.last_activity = datetime.now(timezone.utc)
    db.update(session)

    return {
        "success": True,
        "session_id": session_id,
        "state": state,
        "message": f"Session state updated to {state}",
    }


# Tool 8.4: Add to Cart
def add_to_cart(session_id: str, product_id: str, quantity: int = 1) -> Dict:
    """
    Add product to session cart

    Args:
        session_id: Session ID
        product_id: Product ID
        quantity: Quantity to add

    Returns:
        Dict with updated cart
    """
    session = db.get_by_id(Session, session_id)

    if not session:
        return {"success": False, "error": "Session not found"}

    # Get product details
    product = db.get_by_id(Product, product_id)

    if not product:
        return {"success": False, "error": "Product not found"}

    # Parse existing cart
    cart_items = json.loads(session.cart) if session.cart else []

    # Check if product already in cart
    existing_item = next(
        (item for item in cart_items if item["product_id"] == product_id), None
    )

    if existing_item:
        # Update quantity
        existing_item["quantity"] += quantity
    else:
        # Add new item
        cart_items.append(
            {
                "product_id": product_id,
                "name": product.name,
                "price": product.price,
                "quantity": quantity,
            }
        )

    # Update session
    session.cart = json.dumps(cart_items)
    session.last_activity = datetime.now(timezone.utc)
    db.update(session)

    # Calculate cart total
    cart_total = sum(item["price"] * item["quantity"] for item in cart_items)

    return {
        "success": True,
        "session_id": session_id,
        "product_added": product.name,
        "quantity": quantity,
        "cart": cart_items,
        "cart_count": len(cart_items),
        "cart_total": cart_total,
        "message": f"Added {quantity}x {product.name} to cart",
    }


# Tool 8.5: Get Cart
def get_cart(session_id: str) -> Dict:
    """
    View current cart contents

    Args:
        session_id: Session ID

    Returns:
        Dict with cart items and total
    """
    session = db.get_by_id(Session, session_id)

    if not session:
        return {"success": False, "error": "Session not found"}

    # Parse cart
    cart_items = json.loads(session.cart) if session.cart else []

    if not cart_items:
        return {
            "success": True,
            "session_id": session_id,
            "cart": [],
            "cart_count": 0,
            "cart_total": 0,
            "message": "Cart is empty",
        }

    # Calculate totals
    cart_subtotal = sum(item["price"] * item["quantity"] for item in cart_items)

    return {
        "success": True,
        "session_id": session_id,
        "cart": cart_items,
        "cart_count": len(cart_items),
        "cart_subtotal": cart_subtotal,
        "message": f"Cart has {len(cart_items)} item(s)",
    }
