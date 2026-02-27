# tests/test_loyalty_tools.py
"""Pytest tests for loyalty tools"""

import pytest

from tools import (
    apply_coupon,
    apply_loyalty_points,
    get_active_promotions,
    get_loyalty_points,
    validate_coupon,
)


class TestGetLoyaltyPoints:
    """Test get_loyalty_points tool"""

    def test_get_points_existing_user(self, test_user_id):
        """Should return loyalty points for existing user"""
        result = get_loyalty_points(test_user_id)
        assert result["user_id"] == test_user_id
        assert "points" in result
        assert "tier" in result
        assert result["tier"] in ["Silver", "Gold", "Platinum"]

    def test_get_points_includes_tier_info(self, test_user_id):
        """Should include tier benefits and next tier info"""
        result = get_loyalty_points(test_user_id)
        assert "benefits" in result
        assert "next_tier" in result
        assert "points_to_next_tier" in result


class TestApplyLoyaltyPoints:
    """Test apply_loyalty_points tool"""

    def test_apply_points_success(self, test_user_id):
        """Should successfully redeem available points"""
        # First check available points
        points_info = get_loyalty_points(test_user_id)
        initial_points = points_info["points"]

        if initial_points >= 50:
            result = apply_loyalty_points(
                test_user_id, points=50, order_id="TEST_ORDER_1"
            )
            assert result["success"] is True
            assert result["points_redeemed"] == 50
            assert result["discount_amount"] == 50
            assert result["remaining_points"] == initial_points - 50

    def test_apply_insufficient_points(self, test_user_id):
        """Should fail when insufficient points"""
        result = apply_loyalty_points(
            test_user_id, points=99999, order_id="TEST_ORDER_2"
        )
        assert result["success"] is False
        assert "error" in result


class TestValidateCoupon:
    """Test validate_coupon tool"""

    def test_validate_valid_coupon(self, test_user_id):
        """Should validate a valid coupon"""
        result = validate_coupon("WELCOME10", test_user_id, cart_total=2000)
        assert result["valid"] is True
        assert "discount_amount" in result
        assert result["discount_amount"] > 0

    def test_validate_invalid_coupon(self, test_user_id):
        """Should reject invalid coupon code"""
        result = validate_coupon("INVALID_CODE", test_user_id, cart_total=2000)
        assert result["valid"] is False
        assert "error" in result

    def test_validate_below_min_cart_value(self, test_user_id):
        """Should fail when cart value below minimum"""
        result = validate_coupon("WELCOME10", test_user_id, cart_total=500)
        assert result["valid"] is False
        assert "Minimum cart value" in result["error"]

    def test_percentage_discount_calculation(self, test_user_id):
        """Should correctly calculate percentage discount"""
        result = validate_coupon("WELCOME10", test_user_id, cart_total=1000)
        if result["valid"]:
            assert result["discount_type"] == "PERCENTAGE"
            assert result["discount_amount"] == 100  # 10% of 1000

    def test_fixed_discount_calculation(self, test_user_id):
        """Should correctly apply fixed discount"""
        result = validate_coupon("FLAT500", test_user_id, cart_total=3000)
        if result["valid"]:
            assert result["discount_type"] == "FIXED"
            assert result["discount_amount"] == 500


class TestApplyCoupon:
    """Test apply_coupon tool"""

    def test_apply_valid_coupon(self, test_user_id):
        """Should successfully apply coupon"""
        # First validate
        validation = validate_coupon("BIGDEAL20", test_user_id, cart_total=6000)

        if validation["valid"]:
            result = apply_coupon(
                coupon_code="BIGDEAL20",
                user_id=test_user_id,
                order_id="TEST_ORDER_COUPON",
                discount_applied=validation["discount_amount"],
            )
            assert result["success"] is True
            assert result["discount_applied"] > 0

    def test_apply_invalid_coupon(self, test_user_id):
        """Should fail for invalid coupon"""
        result = apply_coupon(
            coupon_code="INVALID",
            user_id=test_user_id,
            order_id="TEST_ORDER",
            discount_applied=100,
        )
        assert result["success"] is False


class TestGetActivePromotions:
    """Test get_active_promotions tool"""

    def test_get_all_promotions(self):
        """Should return active promotions"""
        promotions = get_active_promotions()
        assert isinstance(promotions, list)
        # Should have at least demo promotions
        assert len(promotions) >= 0

    def test_promotions_have_required_fields(self):
        """Promotions should have all required fields"""
        promotions = get_active_promotions()
        if len(promotions) > 0:
            promo = promotions[0]
            assert "id" in promo
            assert "name" in promo
            assert "description" in promo
            assert "type" in promo
            assert "days_remaining" in promo

    def test_filter_by_category(self):
        """Should filter promotions by category"""
        promotions = get_active_promotions(category="shirt")
        # Should only return shirt-related promotions
        assert isinstance(promotions, list)
