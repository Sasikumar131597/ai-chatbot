# tools/inventory_tools.py
"""
Inventory Agent Tools - Stock management and availability checking
5 tools total
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import uuid
from datetime import datetime, timedelta, timezone  # Add timezone
from typing import Dict, Optional

from sqlmodel import select

from database import db
from models import Inventory, Product, StockReservation


# Tool 3.1: Check Stock
def check_stock(product_id: str, location: str = "all") -> Dict:
    """
    Check real-time stock availability

    Args:
        product_id: Product ID
        location: "all", "warehouse", "store_mumbai", "store_delhi"

    Returns:
        Dict with stock levels by location
    """
    inventory = db.get_by_id(Inventory, product_id)

    if not inventory:
        return {
            "product_id": product_id,
            "error": "Product not found in inventory",
            "available": False,
        }

    stock_data = {
        "product_id": product_id,
        "warehouse_stock": inventory.warehouse_stock,
        "store_mumbai": inventory.store_mumbai,
        "store_delhi": inventory.store_delhi,
        "total_available": (
            inventory.warehouse_stock + inventory.store_mumbai + inventory.store_delhi
        ),
    }

    if location != "all":
        # Return only specific location
        if location == "warehouse":
            stock_data["requested_location"] = inventory.warehouse_stock
        elif location == "store_mumbai":
            stock_data["requested_location"] = inventory.store_mumbai
        elif location == "store_delhi":
            stock_data["requested_location"] = inventory.store_delhi

    stock_data["available"] = stock_data["total_available"] > 0

    return stock_data


# Tool 3.2: Reserve Stock
def reserve_stock(
    product_id: str, quantity: int, session_id: str, ttl_minutes: int = 15
) -> Dict:
    """
    Lock stock during checkout to prevent overselling

    Args:
        product_id: Product ID
        quantity: Number of items to reserve
        session_id: Customer session ID
        ttl_minutes: Time to live for reservation (default 15 mins)

    Returns:
        Dict with reservation details or error
    """
    # Check if enough stock available
    stock = check_stock(product_id)

    if not stock["available"] or stock["total_available"] < quantity:
        return {
            "success": False,
            "error": f"Insufficient stock. Available: {stock.get('total_available', 0)}, Requested: {quantity}",
        }

    # Create reservation
    reservation_id = f"RES_{uuid.uuid4().hex[:8]}"
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=ttl_minutes)  # FIXED

    reservation = StockReservation(
        id=reservation_id,
        product_id=product_id,
        quantity=quantity,
        session_id=session_id,
        expires_at=expires_at,
    )

    db.add(reservation)

    return {
        "success": True,
        "reservation_id": reservation_id,
        "product_id": product_id,
        "quantity": quantity,
        "expires_at": expires_at.isoformat(),
        "message": f"Stock reserved for {ttl_minutes} minutes",
    }


# Tool 3.3: Release Reservation
def release_reservation(reservation_id: str) -> Dict:
    """
    Free reserved stock (cart abandonment, payment failure)

    Args:
        reservation_id: Reservation ID to release

    Returns:
        Dict with success status
    """
    reservation = db.get_by_id(StockReservation, reservation_id)

    if not reservation:
        return {"success": False, "error": "Reservation not found"}

    # Delete reservation
    db.delete(reservation)

    return {
        "success": True,
        "message": f"Reservation {reservation_id} released",
        "product_id": reservation.product_id,
        "quantity": reservation.quantity,
    }


# Tool 3.4: Get Nearby Stores
def get_nearby_stores(
    product_id: str, user_location: Optional[Dict] = None
) -> list[Dict]:
    """
    Find stores with stock for click-and-collect

    Args:
        product_id: Product ID
        user_location: {"lat": 19.0760, "lon": 72.8777} (optional, for distance calc)

    Returns:
        List of stores with stock and distance
    """
    inventory = db.get_by_id(Inventory, product_id)

    if not inventory:
        return []

    # Mock store locations
    stores = [
        {
            "store_id": "store_mumbai",
            "name": "Phoenix Mall Mumbai",
            "address": "High Street Phoenix, Lower Parel, Mumbai",
            "lat": 19.0176,
            "lon": 72.8300,
            "stock": inventory.store_mumbai,
        },
        {
            "store_id": "store_delhi",
            "name": "Select Citywalk Delhi",
            "address": "Saket, New Delhi",
            "lat": 28.5244,
            "lon": 77.2066,
            "stock": inventory.store_delhi,
        },
    ]

    # Filter stores with stock
    available_stores = [s for s in stores if s["stock"] > 0]

    # Calculate distance if user location provided (mock calculation)
    if user_location and "lat" in user_location:
        for store in available_stores:
            # Simple mock distance (in reality, use haversine formula)
            lat_diff = abs(store["lat"] - user_location["lat"])
            lon_diff = abs(store["lon"] - user_location["lon"])
            store["distance_km"] = round(
                (lat_diff + lon_diff) * 111, 1
            )  # Mock conversion

        # Sort by distance
        available_stores.sort(key=lambda x: x["distance_km"])

    return available_stores


# Tool 3.5: Get Delivery ETA
def get_delivery_eta(product_id: str, pincode: str) -> Dict:
    """
    Estimate delivery time based on pincode

    Args:
        product_id: Product ID
        pincode: Customer pincode (e.g., "400001")

    Returns:
        Dict with delivery options and ETAs
    """
    # Check stock availability
    stock = check_stock(product_id)

    if not stock["available"]:
        return {"available": False, "error": "Product out of stock"}

    # Mock pincode-based delivery zones
    # First digit of pincode indicates region
    first_digit = pincode[0] if pincode else "0"

    delivery_zones = {
        "4": {
            "zone": "Mumbai Metro",
            "standard_days": "2-3",
            "express_days": "1",
        },  # Mumbai
        "1": {
            "zone": "Delhi NCR",
            "standard_days": "2-3",
            "express_days": "1",
        },  # Delhi
        "5": {"zone": "South India", "standard_days": "4-6", "express_days": "2-3"},
        "6": {"zone": "South India", "standard_days": "4-6", "express_days": "2-3"},
    }

    zone_info = delivery_zones.get(
        first_digit, {"zone": "Other", "standard_days": "5-7", "express_days": "3-4"}
    )

    return {
        "available": True,
        "product_id": product_id,
        "pincode": pincode,
        "zone": zone_info["zone"],
        "delivery_options": [
            {
                "type": "standard",
                "eta": f"{zone_info['standard_days']} days",
                "charge": 0,
                "description": "Free delivery",
            },
            {
                "type": "express",
                "eta": f"{zone_info['express_days']} day(s)",
                "charge": 200,
                "description": "Express delivery",
            },
        ],
    }
