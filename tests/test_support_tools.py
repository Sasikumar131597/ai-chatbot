# tests/test_support_tools.py
"""Pytest tests for support tools"""

import pytest

from tools import (
    cancel_order,
    check_return_status,
    create_order,
    create_support_ticket,
    get_ticket_status,
    initiate_return,
    track_order,
)
from tools.support_tools import get_faq_answer


class TestTrackOrder:
    """Test track_order tool"""

    def test_track_existing_order(self, test_user_id):
        """Should return tracking info for existing order"""
        # Create an order first
        items = [{"product_id": "p1", "quantity": 1, "price": 8500}]
        order = create_order(
            user_id=test_user_id,
            items=items,
            total_amount=10030,
            payment_txn_id="txn_track_test",
        )

        # Track it
        tracking = track_order(order["order_id"])
        assert tracking["found"] is True
        assert tracking["order_id"] == order["order_id"]
        assert "status" in tracking
        assert "timeline" in tracking

    def test_track_nonexistent_order(self):
        """Should handle non-existent order"""
        result = track_order("INVALID_ORDER_ID")
        assert result["found"] is False
        assert "error" in result


class TestCancelOrder:
    """Test cancel_order tool"""

    def test_cancel_confirmed_order(self, test_user_id):
        """Should cancel order in CONFIRMED status"""
        # Create order
        items = [{"product_id": "p1", "quantity": 1, "price": 8500}]
        order = create_order(
            user_id=test_user_id,
            items=items,
            total_amount=10030,
            payment_txn_id="txn_cancel_test",
        )

        # Cancel it
        result = cancel_order(order["order_id"], reason="Changed mind")
        assert result["success"] is True
        assert result["status"] == "CANCELLED"
        assert "refund_amount" in result

    def test_cancel_nonexistent_order(self):
        """Should fail for invalid order"""
        result = cancel_order("INVALID_ORDER")
        assert result["success"] is False
        assert "error" in result


class TestInitiateReturn:
    """Test initiate_return tool"""

    def test_initiate_return_for_delivered_order(self, test_user_id):
        """Should create return request"""
        # Create and mark as delivered
        items = [{"product_id": "p1", "quantity": 1, "price": 8500}]
        order = create_order(
            user_id=test_user_id,
            items=items,
            total_amount=10030,
            payment_txn_id="txn_return_test",
        )

        # Manually update status to DELIVERED (in real scenario, this happens via fulfillment)
        from database import db
        from models import Order

        order_obj = db.get_by_id(Order, order["order_id"])
        order_obj.status = "DELIVERED"
        db.update(order_obj)

        # Initiate return
        result = initiate_return(
            order_id=order["order_id"],
            product_id="p1",
            reason="Size too small",
            refund_amount=8500,
        )

        assert result["success"] is True
        assert "return_id" in result
        assert result["status"] == "PENDING"

    def test_initiate_return_invalid_order(self):
        """Should fail for non-existent order"""
        result = initiate_return(
            order_id="INVALID", product_id="p1", reason="Test", refund_amount=100
        )
        assert result["success"] is False


class TestCheckReturnStatus:
    """Test check_return_status tool"""

    def test_check_existing_return(self, test_user_id):
        """Should return status for existing return request"""
        # Create delivered order and return
        items = [{"product_id": "p1", "quantity": 1, "price": 8500}]
        order = create_order(
            user_id=test_user_id,
            items=items,
            total_amount=10030,
            payment_txn_id="txn_return_status_test",
        )

        # Mark as delivered
        from database import db
        from models import Order

        order_obj = db.get_by_id(Order, order["order_id"])
        order_obj.status = "DELIVERED"
        db.update(order_obj)

        # Create return
        return_req = initiate_return(
            order_id=order["order_id"],
            product_id="p1",
            reason="Damaged",
            refund_amount=8500,
        )

        # Check status
        status = check_return_status(return_req["return_id"])
        assert status["found"] is True
        assert status["return_id"] == return_req["return_id"]

    def test_check_nonexistent_return(self):
        """Should handle invalid return ID"""
        result = check_return_status("INVALID_RETURN_ID")
        assert result["found"] is False


class TestCreateSupportTicket:
    """Test create_support_ticket tool"""

    def test_create_general_ticket(self, test_user_id):
        """Should create support ticket"""
        result = create_support_ticket(
            user_id=test_user_id,
            category="GENERAL",
            subject="Product inquiry",
            description="I have a question about product sizes",
        )

        assert result["success"] is True
        assert "ticket_id" in result
        assert result["status"] == "OPEN"
        assert "priority" in result

    def test_create_urgent_ticket(self, test_user_id):
        """Should set HIGH priority for urgent tickets"""
        result = create_support_ticket(
            user_id=test_user_id,
            category="DELIVERY",
            subject="Urgent delivery issue",
            description="Need this urgently delivered ASAP",
        )

        assert result["success"] is True
        assert result["priority"] == "HIGH"


class TestGetTicketStatus:
    """Test get_ticket_status tool"""

    def test_get_existing_ticket(self, test_user_id):
        """Should return ticket details"""
        # Create ticket
        ticket = create_support_ticket(
            user_id=test_user_id,
            category="PAYMENT",
            subject="Payment failed",
            description="My payment was declined",
        )

        # Get status
        status = get_ticket_status(ticket["ticket_id"])
        assert status["found"] is True
        assert status["ticket_id"] == ticket["ticket_id"]
        assert status["category"] == "PAYMENT"

    def test_get_nonexistent_ticket(self):
        """Should handle invalid ticket ID"""
        result = get_ticket_status("INVALID_TICKET")
        assert result["found"] is False


class TestGetFAQAnswer:
    """Test get_faq_answer tool"""

    def test_return_policy_question(self):
        """Should answer return policy questions"""
        result = get_faq_answer("What is your return policy?")

        assert result["found"] is True
        assert "30 days" in result["answer"]
        assert result["category"] == "RETURN"
        assert result["confidence"] > 0

    def test_shipping_time_question(self):
        """Should answer shipping questions"""
        result = get_faq_answer("How long does delivery take?")

        assert result["found"] is True
        assert "3-5" in result["answer"] or "days" in result["answer"]
        assert result["category"] == "SHIPPING"

    def test_payment_methods_question(self):
        """Should answer payment questions"""
        result = get_faq_answer("What payment methods do you accept?")

        assert result["found"] is True
        assert "UPI" in result["answer"] or "Card" in result["answer"]
        assert result["category"] == "PAYMENT"

    def test_loyalty_points_question(self):
        """Should answer loyalty questions"""
        result = get_faq_answer("How do loyalty points work?")

        assert result["found"] is True
        assert "points" in result["answer"].lower()
        assert result["category"] == "LOYALTY"

    def test_category_filter(self):
        """Should filter by category"""
        result = get_faq_answer("What is the return policy?", category="RETURN")

        assert result["found"] is True
        assert result["category"] == "RETURN"

    def test_keyword_matching(self):
        """Should match by keywords"""
        result = get_faq_answer("when will my order arrive")

        assert result["found"] is True
        assert result["category"] in ["SHIPPING", "GENERAL"]

    def test_no_match_question(self):
        """Should handle unmatched questions gracefully"""
        result = get_faq_answer("xyz random question that doesn't match anything")

        assert result["found"] is False
        assert "support ticket" in result["answer"].lower()
        assert result["related_action"] == "create_support_ticket"

    def test_related_action_provided(self):
        """Should suggest related actions"""
        result = get_faq_answer("How do I track my order?")

        if result["found"]:
            assert "related_action" in result
            # Should suggest track_order action
            assert result["related_action"] in ["track_order", None]
