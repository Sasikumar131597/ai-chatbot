# tests/test_session_tools.py
"""Pytest tests for session tools"""

import pytest

from tools import (
    add_to_cart,
    create_session,
    get_cart,
    get_session,
    update_session_state,
)


class TestCreateSession:
    """Test create_session tool"""

    def test_create_new_session(self, test_user_id):
        """Should create a new session"""
        result = create_session(user_id=test_user_id, channel="web")

        assert result["success"] is True
        assert "session_id" in result
        assert result["user_id"] == test_user_id
        assert result["channel"] == "web"
        assert result["state"] == "GREETING"

    def test_create_mobile_session(self, test_user_id):
        """Should support different channels"""
        result = create_session(user_id=test_user_id, channel="mobile")

        assert result["success"] is True
        assert result["channel"] == "mobile"


class TestGetSession:
    """Test get_session tool"""

    def test_get_existing_session(self, test_user_id):
        """Should retrieve session data"""
        # Create session first
        created = create_session(user_id=test_user_id, channel="web")

        # Get it
        result = get_session(created["session_id"])

        assert result["found"] is True
        assert result["session_id"] == created["session_id"]
        assert result["user_id"] == test_user_id
        assert "cart" in result
        assert "state" in result

    def test_get_nonexistent_session(self):
        """Should handle invalid session ID"""
        result = get_session("invalid_session_id")

        assert result["found"] is False
        assert "error" in result


class TestUpdateSessionState:
    """Test update_session_state tool"""

    def test_update_to_browsing(self, test_user_id):
        """Should update session state"""
        # Create session
        session = create_session(user_id=test_user_id)

        # Update state
        result = update_session_state(session["session_id"], state="BROWSING")

        assert result["success"] is True
        assert result["state"] == "BROWSING"

    def test_update_to_checkout(self, test_user_id):
        """Should track checkout state"""
        session = create_session(user_id=test_user_id)

        result = update_session_state(session["session_id"], state="CHECKOUT")

        assert result["success"] is True
        assert result["state"] == "CHECKOUT"

    def test_update_invalid_session(self):
        """Should fail for non-existent session"""
        result = update_session_state("invalid_id", state="BROWSING")

        assert result["success"] is False
        assert "error" in result


class TestAddToCart:
    """Test add_to_cart tool"""

    def test_add_product_to_cart(self, test_user_id):
        """Should add product to cart"""
        # Create session
        session = create_session(user_id=test_user_id)

        # Add product
        result = add_to_cart(
            session_id=session["session_id"], product_id="p1", quantity=1
        )

        assert result["success"] is True
        assert result["cart_count"] == 1
        assert "cart_total" in result
        assert len(result["cart"]) == 1
        assert result["cart"][0]["product_id"] == "p1"

    def test_add_multiple_products(self, test_user_id):
        """Should handle multiple different products"""
        session = create_session(user_id=test_user_id)

        # Add first product
        add_to_cart(session["session_id"], "p1", 1)

        # Add second product
        result = add_to_cart(session["session_id"], "p2", 2)

        assert result["success"] is True
        assert result["cart_count"] == 2

    def test_add_same_product_twice(self, test_user_id):
        """Should increment quantity for same product"""
        session = create_session(user_id=test_user_id)

        # Add product
        add_to_cart(session["session_id"], "p1", 1)

        # Add same product again
        result = add_to_cart(session["session_id"], "p1", 1)

        assert result["success"] is True
        assert result["cart_count"] == 1  # Still one unique product
        # Quantity should be 2
        assert result["cart"][0]["quantity"] == 2

    def test_add_invalid_product(self, test_user_id):
        """Should fail for non-existent product"""
        session = create_session(user_id=test_user_id)

        result = add_to_cart(session["session_id"], "invalid_product", 1)

        assert result["success"] is False
        assert "error" in result


class TestGetCart:
    """Test get_cart tool"""

    def test_get_empty_cart(self, test_user_id):
        """Should return empty cart for new session"""
        session = create_session(user_id=test_user_id)

        result = get_cart(session["session_id"])

        assert result["success"] is True
        assert result["cart_count"] == 0
        assert result["cart_total"] == 0

    def test_get_cart_with_items(self, test_user_id):
        """Should return cart with items"""
        session = create_session(user_id=test_user_id)

        # Add some products
        add_to_cart(session["session_id"], "p1", 1)
        add_to_cart(session["session_id"], "p3", 2)

        # Get cart
        result = get_cart(session["session_id"])

        assert result["success"] is True
        assert result["cart_count"] == 2
        assert "cart_subtotal" in result
        assert result["cart_subtotal"] > 0

    def test_get_cart_invalid_session(self):
        """Should fail for invalid session"""
        result = get_cart("invalid_session")

        assert result["success"] is False
        assert "error" in result
