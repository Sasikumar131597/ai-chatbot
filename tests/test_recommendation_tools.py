# tests/test_recommendation_tools.py
"""Pytest tests for recommendation tools"""

import pytest

from tools import (
    get_bundle_suggestions,
    get_customer_purchase_history,
    get_product_details,
    get_similar_products,
    get_trending_products,
    search_products,
)


class TestSearchProducts:
    """Test search_products tool"""

    def test_search_by_keyword(self):
        """Should find products matching keyword"""
        results = search_products("blue")
        assert len(results) > 0
        assert any(
            "blue" in p.name.lower() or "blue" in (p.tags or "").lower()
            for p in results
        )

    def test_search_with_price_filter(self):
        """Should respect price_max filter"""
        results = search_products("shirt", {"price_max": 2000})
        assert len(results) > 0
        assert all(p.price <= 2000 for p in results)

    def test_search_no_results(self):
        """Should return empty list for no matches"""
        results = search_products("nonexistent_product_xyz")
        assert len(results) == 0


class TestGetProductDetails:
    """Test get_product_details tool"""

    def test_get_existing_product(self, test_product_id):
        """Should return product details for valid ID"""
        product = get_product_details(test_product_id)
        assert product is not None
        assert product.id == test_product_id
        assert product.name is not None
        assert product.price > 0

    def test_get_nonexistent_product(self):
        """Should return None for invalid ID"""
        product = get_product_details("invalid_id_123")
        assert product is None


class TestGetSimilarProducts:
    """Test get_similar_products tool"""

    def test_get_similar_products(self, test_product_id):
        """Should return products with similar tags"""
        similar = get_similar_products(test_product_id, limit=3)
        assert len(similar) <= 3
        # All returned products should have IDs different from reference
        assert all(p.id != test_product_id for p in similar)

    def test_similar_products_limit(self, test_product_id):
        """Should respect limit parameter"""
        similar = get_similar_products(test_product_id, limit=2)
        assert len(similar) <= 2


class TestGetBundleSuggestions:
    """Test get_bundle_suggestions tool"""

    def test_bundle_for_suit(self):
        """Should suggest shirt and shoes for suit"""
        bundles = get_bundle_suggestions(["p1"])  # Navy suit
        assert len(bundles) > 0
        # Check if bundle contains complementary items
        assert any("Corporate" in b["bundle_name"] for b in bundles)

    def test_bundle_empty_cart(self):
        """Should handle empty cart gracefully"""
        bundles = get_bundle_suggestions([])
        # Might return empty or general suggestions
        assert isinstance(bundles, list)


class TestGetTrendingProducts:
    """Test get_trending_products tool"""

    def test_get_trending_default(self):
        """Should return trending products"""
        trending = get_trending_products(limit=5)
        assert len(trending) <= 5
        assert all(p.stock > 0 for p in trending)

    def test_trending_respects_limit(self):
        """Should respect limit parameter"""
        trending = get_trending_products(limit=3)
        assert len(trending) <= 3


class TestGetCustomerPurchaseHistory:
    """Test get_customer_purchase_history tool"""

    def test_get_history_returns_list(self, test_user_id):
        """Should return a list of purchase history"""
        history = get_customer_purchase_history(test_user_id)
        assert isinstance(history, list)

    def test_get_history_structure(self, test_user_id):
        """Should return properly structured history items"""
        history = get_customer_purchase_history(test_user_id)

        if len(history) > 0:
            # Verify structure of history items
            item = history[0]
            assert "product_id" in item
            assert "product_name" in item
            assert "quantity" in item
            assert "price_paid" in item

    def test_get_history_for_nonexistent_user(self):
        """Should return empty list for non-existent user"""
        history = get_customer_purchase_history("nonexistent_user_12345")
        assert isinstance(history, list)
        assert len(history) == 0
