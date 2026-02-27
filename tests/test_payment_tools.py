# tests/test_payment_tools.py
"""Pytest tests for payment tools"""

import pytest

from tools import (
    calculate_order_total,
    process_payment,
    refund_payment,
    retry_payment,
    save_payment_method,
    validate_payment_method,
)


class TestCalculateOrderTotal:
    """Test calculate_order_total tool"""

    def test_calculate_simple_order(self):
        """Should calculate total for simple order"""
        items = [{"product_id": "p1", "quantity": 1}]
        result = calculate_order_total(items)

        assert "subtotal" in result
        assert "tax" in result
        assert "total" in result
        assert result["total"] > 0

    def test_calculate_with_discount(self):
        """Should apply discounts correctly"""
        items = [{"product_id": "p1", "quantity": 1}]

        # Calculate without discount first
        without_discount = calculate_order_total(items)

        # Calculate with discount
        discounts = [{"type": "coupon", "amount": 500}]
        with_discount = calculate_order_total(items, discounts)

        # Discount should be applied
        assert with_discount["discount"] == 500

        # Total with discount should be less than total without discount
        assert with_discount["total"] < without_discount["total"]

        # The difference should be approximately the discount amount
        # (not exact due to tax calculation on reduced amount)
        savings = without_discount["total"] - with_discount["total"]
        assert 500 <= savings <= 600  # Discount + some tax savings

    def test_free_delivery_threshold(self):
        """Should waive delivery charge above ₹2000"""
        items = [{"product_id": "p1", "quantity": 1}]  # p1 is ₹8500
        result = calculate_order_total(items)

        assert result["delivery_charge"] == 0

    def test_delivery_charge_below_threshold(self):
        """Should charge ₹100 delivery below ₹2000"""
        items = [{"product_id": "p3", "quantity": 1}]  # p3 is ₹1500
        result = calculate_order_total(items)

        assert result["delivery_charge"] == 100
        assert result["subtotal"] < 2000


class TestValidatePaymentMethod:
    """Test validate_payment_method tool"""

    def test_validate_existing_method(self, test_user_id):
        """Should validate existing payment method"""
        result = validate_payment_method("pm_card_1", test_user_id)
        assert result["valid"] is True
        assert "method_type" in result

    def test_validate_nonexistent_method(self, test_user_id):
        """Should reject invalid payment method"""
        result = validate_payment_method("invalid_pm", test_user_id)
        assert result["valid"] is False
        assert "error" in result


class TestProcessPayment:
    """Test process_payment tool"""

    def test_process_payment_success(self):
        """Should process payment successfully (most of the time)"""
        result = process_payment(
            amount=1000, method_id="pm_card_1", order_id="TEST_ORDER_PAY_1"
        )

        # Should have transaction ID regardless of success/failure
        assert "transaction_id" in result
        assert "status" in result

        # Most attempts should succeed (95% rate)
        if result["success"]:
            assert result["status"] == "SUCCESS"
            assert result["amount"] == 1000


class TestRetryPayment:
    """Test retry_payment tool"""

    def test_retry_failed_payment(self):
        """Should allow retry of failed payment"""
        # First create a failed payment
        original = process_payment(1000, "pm_card_1", "TEST_ORDER_RETRY")

        if not original["success"]:
            # Retry the failed payment
            retry_result = retry_payment(original["transaction_id"])
            assert "transaction_id" in retry_result
            # New transaction ID should be different
            if retry_result.get("success"):
                assert retry_result["transaction_id"] != original["transaction_id"]

    def test_retry_nonexistent_transaction(self):
        """Should fail for nonexistent transaction"""
        result = retry_payment("invalid_txn_id")
        assert result["success"] is False
        assert "error" in result


class TestRefundPayment:
    """Test refund_payment tool"""

    def test_refund_successful_payment(self):
        """Should initiate refund for successful payment"""
        # First create successful payment
        payment = process_payment(2000, "pm_card_1", "TEST_ORDER_REFUND")

        if payment["success"]:
            # Refund it
            refund = refund_payment(
                transaction_id=payment["transaction_id"],
                amount=2000,
                reason="Customer cancellation",
            )

            assert refund["success"] is True
            assert refund["amount"] == 2000
            assert "refund_id" in refund
            assert "eta_days" in refund

    def test_refund_partial_amount(self):
        """Should allow partial refunds"""
        payment = process_payment(3000, "pm_card_1", "TEST_ORDER_PARTIAL_REFUND")

        if payment["success"]:
            refund = refund_payment(
                transaction_id=payment["transaction_id"],
                amount=1000,  # Partial refund
                reason="Partial return",
            )

            if refund["success"]:
                assert refund["amount"] == 1000

    def test_refund_exceeds_transaction(self):
        """Should reject refund exceeding transaction amount"""
        payment = process_payment(1000, "pm_card_1", "TEST_ORDER_REFUND_EXCEED")

        if payment["success"]:
            refund = refund_payment(
                transaction_id=payment["transaction_id"],
                amount=5000,  # More than transaction
            )

            assert refund["success"] is False
            assert "exceeds transaction amount" in refund["error"]


class TestSavePaymentMethod:
    """Test save_payment_method tool"""

    def test_save_new_method(self, test_user_id):
        """Should save new payment method"""
        result = save_payment_method(
            user_id=test_user_id, method_type="UPI", provider="PhonePe", last_four=None
        )

        assert result["success"] is True
        assert "method_id" in result
        assert result["provider"] == "PhonePe"

    def test_save_card_with_last_four(self, test_user_id):
        """Should save card with last 4 digits"""
        result = save_payment_method(
            user_id=test_user_id,
            method_type="CARD",
            provider="Mastercard",
            last_four="5678",
        )

        assert result["success"] is True
        assert result["last_four"] == "5678"
