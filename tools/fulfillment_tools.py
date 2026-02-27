# tools/fulfillment_tools.py
"""
Fulfillment Agent Tools - Order creation, delivery scheduling, and shipping
6 tools total
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Dict, List, Optional

from sqlmodel import select

from database import db
from models import DeliverySlot, Inventory, Order, OrderItem, Shipment, StorePickup


# Tool 5.1: Create Order
def create_order(
    user_id: str,
    items: List[Dict],
    total_amount: float,
    payment_txn_id: str,
    delivery_address: Optional[str] = None,
) -> Dict:
    """
    Generate order after successful payment

    Args:
        user_id: Customer ID
        items: List of {"product_id": "p1", "quantity": 2, "price": 8500}
        total_amount: Final order amount
        payment_txn_id: Transaction ID from payment
        delivery_address: Shipping address

    Returns:
        Dict with order details
    """
    order_id = f"ORD{datetime.now(timezone.utc).strftime('%Y%m%d')}{uuid.uuid4().hex[:6].upper()}"

    # Create order
    order = Order(
        id=order_id,
        user_id=user_id,
        status="CONFIRMED",
        total_amount=total_amount,
        payment_txn_id=payment_txn_id,
        delivery_address=delivery_address,
    )
    db.add(order)

    # Create order items
    order_items = []
    for item in items:
        order_item = OrderItem(
            order_id=order_id,
            product_id=item["product_id"],
            quantity=item["quantity"],
            price=item["price"],
        )
        order_items.append(order_item)

    db.add_all(order_items)

    return {
        "success": True,
        "order_id": order_id,
        "status": "CONFIRMED",
        "total_amount": total_amount,
        "items_count": len(items),
        "created_at": order.created_at.isoformat(),
        "message": f"Order {order_id} created successfully",
    }


# Tool 5.2: Get Delivery Slots
def get_delivery_slots(pincode: str, date_str: Optional[str] = None) -> List[Dict]:
    """
    Show available delivery time slots

    Args:
        pincode: Delivery pincode
        date_str: Date in YYYY-MM-DD format (default: tomorrow)

    Returns:
        List of available slots
    """
    if date_str:
        slot_date = date.fromisoformat(date_str)
    else:
        slot_date = date.today() + timedelta(days=1)  # Tomorrow

    with db.get_session() as session:
        statement = select(DeliverySlot).where(
            DeliverySlot.pincode == pincode, DeliverySlot.date == slot_date
        )
        slots = session.exec(statement).all()

        available_slots = []
        for slot in slots:
            if slot.booked < slot.capacity:
                available_slots.append(
                    {
                        "id": slot.id,
                        "date": slot.date.isoformat(),
                        "slot": slot.slot,
                        "available": slot.capacity - slot.booked,
                        "capacity": slot.capacity,
                    }
                )

        return available_slots


# Tool 5.3: Book Delivery Slot
def book_delivery_slot(order_id: str, slot_id: int) -> Dict:
    """
    Reserve delivery time window

    Args:
        order_id: Order ID
        slot_id: Delivery slot ID

    Returns:
        Dict with booking confirmation
    """
    slot = db.get_by_id(DeliverySlot, slot_id)

    if not slot:
        return {"success": False, "error": "Delivery slot not found"}

    if slot.booked >= slot.capacity:
        return {"success": False, "error": "Delivery slot is full"}

    # Update order with slot
    order = db.get_by_id(Order, order_id)
    if not order:
        return {"success": False, "error": "Order not found"}

    order.delivery_slot = f"{slot.date.isoformat()} {slot.slot}"
    db.update(order)

    # Increment booked count
    slot.booked += 1
    db.update(slot)

    return {
        "success": True,
        "order_id": order_id,
        "delivery_date": slot.date.isoformat(),
        "delivery_slot": slot.slot,
        "message": f"Delivery scheduled for {slot.date.isoformat()} between {slot.slot}",
    }


# Tool 5.4: Reserve Store Pickup
def reserve_store_pickup(order_id: str, store_id: str) -> Dict:
    """
    Click-and-collect booking

    Args:
        order_id: Order ID
        store_id: Store ID (e.g., "store_mumbai")

    Returns:
        Dict with pickup details
    """
    order = db.get_by_id(Order, order_id)

    if not order:
        return {"success": False, "error": "Order not found"}

    # Generate pickup code
    pickup_code = f"PICK{uuid.uuid4().hex[:6].upper()}"

    # Store location map
    stores = {
        "store_mumbai": {
            "name": "Phoenix Mall Mumbai",
            "address": "High Street Phoenix, Lower Parel, Mumbai - 400013",
        },
        "store_delhi": {
            "name": "Select Citywalk Delhi",
            "address": "Saket, New Delhi - 110017",
        },
    }

    store_info = stores.get(store_id, {"name": "Store", "address": "Store address"})

    # Create pickup record
    pickup = StorePickup(
        order_id=order_id, store_id=store_id, pickup_code=pickup_code, status="READY"
    )
    db.add(pickup)

    # Update order status
    order.status = "READY_FOR_PICKUP"
    db.update(order)

    return {
        "success": True,
        "order_id": order_id,
        "pickup_code": pickup_code,
        "store_name": store_info["name"],
        "store_address": store_info["address"],
        "message": f"Order ready for pickup. Show code {pickup_code} at store",
        "instructions": "Visit the store within 7 days with order confirmation and pickup code",
    }


# Tool 5.5: Decrement Inventory
def decrement_inventory(product_id: str, quantity: int) -> Dict:
    """
    Reduce stock after order confirmed

    Args:
        product_id: Product ID
        quantity: Quantity to deduct

    Returns:
        Dict with success status
    """
    inventory = db.get_by_id(Inventory, product_id)

    if not inventory:
        return {"success": False, "error": "Product not found in inventory"}

    # Deduct from warehouse first
    if inventory.warehouse_stock >= quantity:
        inventory.warehouse_stock -= quantity
    else:
        # Deduct from warehouse and stores
        remaining = quantity - inventory.warehouse_stock
        inventory.warehouse_stock = 0

        if inventory.store_mumbai >= remaining:
            inventory.store_mumbai -= remaining
        elif inventory.store_mumbai + inventory.store_delhi >= remaining:
            remaining -= inventory.store_mumbai
            inventory.store_mumbai = 0
            inventory.store_delhi -= remaining
        else:
            return {
                "success": False,
                "error": "Insufficient inventory across all locations",
            }

    db.update(inventory)

    return {
        "success": True,
        "product_id": product_id,
        "quantity_deducted": quantity,
        "remaining_stock": inventory.warehouse_stock
        + inventory.store_mumbai
        + inventory.store_delhi,
    }


# Tool 5.6: Generate Shipping Label
def generate_shipping_label(order_id: str, carrier: Optional[str] = "BlueDart") -> Dict:
    """
    Create shipping label and tracking number

    Args:
        order_id: Order ID
        carrier: Shipping carrier name

    Returns:
        Dict with tracking details
    """
    order = db.get_by_id(Order, order_id)

    if not order:
        return {"success": False, "error": "Order not found"}

    # Generate tracking number
    tracking_number = f"{carrier[:3].upper()}{uuid.uuid4().hex[:10].upper()}"

    # Estimate delivery (3-5 days)
    estimated_delivery = date.today() + timedelta(days=4)

    # Create shipment record
    shipment = Shipment(
        order_id=order_id,
        tracking_number=tracking_number,
        carrier=carrier,
        status="PENDING",
        label_url=f"https://shipping.example.com/labels/{tracking_number}.pdf",
        estimated_delivery=estimated_delivery,
    )
    db.add(shipment)

    # Update order status
    order.status = "PROCESSING"
    db.update(order)

    return {
        "success": True,
        "order_id": order_id,
        "tracking_number": tracking_number,
        "carrier": carrier,
        "label_url": shipment.label_url,
        "estimated_delivery": estimated_delivery.isoformat(),
        "message": f"Shipping label generated. Track at: {tracking_number}",
    }
