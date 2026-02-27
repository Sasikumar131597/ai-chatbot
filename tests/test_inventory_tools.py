# tests/test_inventory_tools.py
"""Pytest tests for inventory tools"""

import pytest

from tools import (
    check_stock,
    get_delivery_eta,
    get_nearby_stores,
    release_reservation,
    reserve_stock,
)


class TestCheckStock:
    """Test check_stock tool"""

    def test_check_stock_existing_product(self, test_product_id):
        """Should return stock details for valid product"""
        stock = check_stock(test_product_id)
        assert stock["product_id"] == test_product_id
        assert "warehouse_stock" in stock
        assert "store_mumbai" in stock
        assert "store_delhi" in stock
        assert "total_available" in stock
        assert stock["available"] is True

    def test_check_stock_nonexistent_product(self):
        """Should handle nonexistent product gracefully"""
        stock = check_stock("invalid_product_id")
        assert "error" in stock
        assert stock["available"] is False

    def test_check_stock_specific_location(self, test_product_id):
        """Should return specific location stock when requested"""
        stock = check_stock(test_product_id, location="warehouse")
        assert "requested_location" in stock


class TestReserveStock:
    """Test reserve_stock tool"""

    def test_reserve_available_stock(self, test_product_id, test_session_id):
        """Should successfully reserve available stock"""
        result = reserve_stock(test_product_id, quantity=1, session_id=test_session_id)
        assert result["success"] is True
        assert "reservation_id" in result
        assert "expires_at" in result

        # Clean up: release reservation
        if result["success"]:
            release_reservation(result["reservation_id"])

    def test_reserve_insufficient_stock(self, test_product_id, test_session_id):
        """Should fail when requesting more than available"""
        result = reserve_stock(
            test_product_id, quantity=999, session_id=test_session_id
        )
        assert result["success"] is False
        assert "error" in result

    def test_reserve_with_custom_ttl(self, test_product_id, test_session_id):
        """Should respect custom TTL"""
        result = reserve_stock(
            test_product_id, quantity=1, session_id=test_session_id, ttl_minutes=30
        )
        assert result["success"] is True

        # Clean up
        if result["success"]:
            release_reservation(result["reservation_id"])


class TestReleaseReservation:
    """Test release_reservation tool"""

    def test_release_existing_reservation(self, test_product_id, test_session_id):
        """Should release a valid reservation"""
        # First create a reservation
        reserve_result = reserve_stock(
            test_product_id, quantity=1, session_id=test_session_id
        )
        assert reserve_result["success"] is True

        # Then release it
        release_result = release_reservation(reserve_result["reservation_id"])
        assert release_result["success"] is True
        assert release_result["product_id"] == test_product_id

    def test_release_nonexistent_reservation(self):
        """Should handle invalid reservation ID"""
        result = release_reservation("invalid_reservation_id")
        assert result["success"] is False
        assert "error" in result


class TestGetNearbyStores:
    """Test get_nearby_stores tool"""

    def test_get_stores_with_stock(self, test_product_id):
        """Should return stores that have stock"""
        stores = get_nearby_stores(test_product_id)
        assert isinstance(stores, list)
        # All returned stores should have stock > 0
        assert all(s["stock"] > 0 for s in stores)

    def test_get_stores_with_location(self, test_product_id, mumbai_location):
        """Should calculate distance when location provided"""
        stores = get_nearby_stores(test_product_id, user_location=mumbai_location)
        # Should have distance field
        if len(stores) > 0:
            assert "distance_km" in stores[0]
            # Stores should be sorted by distance
            distances = [s["distance_km"] for s in stores]
            assert distances == sorted(distances)


class TestGetDeliveryETA:
    """Test get_delivery_eta tool"""

    def test_get_eta_valid_pincode(self, test_product_id, mumbai_pincode):
        """Should return delivery options for valid pincode"""
        eta = get_delivery_eta(test_product_id, mumbai_pincode)
        assert eta["available"] is True
        assert "delivery_options" in eta
        assert len(eta["delivery_options"]) > 0

        # Check standard delivery option exists
        assert any(opt["type"] == "standard" for opt in eta["delivery_options"])

    def test_eta_has_zone_info(self, test_product_id, mumbai_pincode):
        """Should include zone information"""
        eta = get_delivery_eta(test_product_id, mumbai_pincode)
        assert "zone" in eta
        assert eta["zone"] == "Mumbai Metro"

    def test_eta_out_of_stock(self):
        """Should handle out of stock products"""
        # Assuming we don't have a product with 0 stock in test data
        # This test might need adjustment based on your data
        pass
