# tests/test_fulfillment_tools.py
"""Pytest tests for fulfillment tools"""

from datetime import date, timedelta

import pytest

from tools import (
    book_delivery_slot,
    create_order,
    decrement_inventory,
    generate_shipping_label,
    get_delivery_slots,
    reserve_store_pickup,
)


class TestCreateOrder:
    """Test create_order tool"""

    def test_create_simple_order(self, test_user_id):
        """Should create order with items"""
        items = [{"product_id": "p1", "quantity": 1, "price": 8500}]

        result = create_order(
            user_id=test_user_id,
            items=items,
            total_amount=10030,  # With tax
            payment_txn_id="txn_test_123",
            delivery_address="123 Test St, Mumbai",
        )

        assert result["success"] is True
        assert "order_id" in result
        assert result["status"] == "CONFIRMED"
        assert result["items_count"] == 1


class TestGetDeliverySlots:
    """Test get_delivery_slots tool"""

    def test_get_slots_for_tomorrow(self):
        """Should return available slots for tomorrow"""
        tomorrow = (date.today() + timedelta(days=1)).isoformat()
        slots = get_delivery_slots(pincode="400001", date_str=tomorrow)

        assert isinstance(slots, list)
        # Should have some slots available
        if len(slots) > 0:
            slot = slots[0]
            assert "id" in slot
            assert "date" in slot
            assert "slot" in slot
            assert "available" in slot

    def test_get_slots_default_tomorrow(self):
        """Should default to tomorrow if no date specified"""
        slots = get_delivery_slots(pincode="400001")
        assert isinstance(slots, list)


class TestBookDeliverySlot:
    """Test book_delivery_slot tool"""

    def test_book_available_slot(self, test_user_id):
        """Should book an available delivery slot"""
        # First create an order
        items = [{"product_id": "p1", "quantity": 1, "price": 8500}]
        order_result = create_order(
            user_id=test_user_id,
            items=items,
            total_amount=10030,
            payment_txn_id="txn_slot_test",
        )

        # Get available slots
        tomorrow = (date.today() + timedelta(days=1)).isoformat()
        slots = get_delivery_slots(pincode="400001", date_str=tomorrow)

        if len(slots) > 0:
            # Book the first slot
            booking = book_delivery_slot(
                order_id=order_result["order_id"], slot_id=slots[0]["id"]
            )

            assert booking["success"] is True
            assert "delivery_date" in booking
            assert "delivery_slot" in booking

    def test_book_nonexistent_slot(self, test_user_id):
        """Should fail for invalid slot ID"""
        items = [{"product_id": "p1", "quantity": 1, "price": 8500}]
        order_result = create_order(
            user_id=test_user_id,
            items=items,
            total_amount=10030,
            payment_txn_id="txn_slot_fail",
        )

        result = book_delivery_slot(
            order_id=order_result["order_id"],
            slot_id=99999,  # Non-existent
        )

        assert result["success"] is False
        assert "error" in result


class TestReserveStorePickup:
    """Test reserve_store_pickup tool"""

    def test_reserve_pickup_mumbai(self, test_user_id):
        """Should reserve store pickup"""
        # Create order first
        items = [{"product_id": "p1", "quantity": 1, "price": 8500}]
        order_result = create_order(
            user_id=test_user_id,
            items=items,
            total_amount=10030,
            payment_txn_id="txn_pickup_test",
        )

        # Reserve pickup
        pickup = reserve_store_pickup(
            order_id=order_result["order_id"], store_id="store_mumbai"
        )

        assert pickup["success"] is True
        assert "pickup_code" in pickup
        assert "store_name" in pickup
        assert pickup["store_name"] == "Phoenix Mall Mumbai"

    def test_reserve_pickup_invalid_order(self):
        """Should fail for non-existent order"""
        result = reserve_store_pickup(order_id="INVALID_ORDER", store_id="store_mumbai")

        assert result["success"] is False
        assert "error" in result


class TestDecrementInventory:
    """Test decrement_inventory tool"""

    def test_decrement_available_stock(self):
        """Should deduct stock from warehouse"""
        # Use p2 which has more stock (beige chinos - 25 total initially)
        result = decrement_inventory(product_id="p2", quantity=2)

        assert result["success"] is True
        assert result["quantity_deducted"] == 2
        assert "remaining_stock" in result

    def test_decrement_exceeds_stock(self):
        """Should fail when insufficient inventory"""
        result = decrement_inventory(product_id="p1", quantity=9999)

        assert result["success"] is False
        assert "error" in result

    def test_decrement_nonexistent_product(self):
        """Should fail for invalid product"""
        result = decrement_inventory(product_id="invalid_product", quantity=1)

        assert result["success"] is False
        assert "error" in result


class TestGenerateShippingLabel:
    """Test generate_shipping_label tool"""

    def test_generate_label_for_order(self, test_user_id):
        """Should generate tracking number and label"""
        # Create order
        items = [{"product_id": "p1", "quantity": 1, "price": 8500}]
        order_result = create_order(
            user_id=test_user_id,
            items=items,
            total_amount=10030,
            payment_txn_id="txn_shipping_test",
        )

        # Generate label
        shipping = generate_shipping_label(
            order_id=order_result["order_id"], carrier="BlueDart"
        )

        assert shipping["success"] is True
        assert "tracking_number" in shipping
        assert shipping["carrier"] == "BlueDart"
        assert "estimated_delivery" in shipping

    def test_generate_label_invalid_order(self):
        """Should fail for non-existent order"""
        result = generate_shipping_label(order_id="INVALID_ORDER")

        assert result["success"] is False
        assert "error" in result
