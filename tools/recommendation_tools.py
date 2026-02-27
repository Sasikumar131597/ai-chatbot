# tools/recommendation_tools.py
"""
Recommendation Agent Tools - Product discovery and personalization
6 tools total
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from typing import Dict, List, Optional

from sqlmodel import and_, func, or_, select

from database import db
from models import Order, OrderItem, Product


# Tool 2.1: Search Products
def search_products(query: str, filters: Optional[Dict] = None) -> List[Product]:
    """
    Search products by name or tags

    Args:
        query: Search text (e.g., "blue suit")
        filters: Optional filters like {"price_max": 10000, "category": "formal"}

    Returns:
        List of matching products
    """
    with db.get_session() as session:
        # Base query
        statement = select(Product).where(
            or_(Product.name.contains(query), Product.tags.contains(query))
        )

        # Apply filters
        if filters:
            if "price_max" in filters:
                statement = statement.where(Product.price <= filters["price_max"])
            if "price_min" in filters:
                statement = statement.where(Product.price >= filters["price_min"])
            if "category" in filters:
                statement = statement.where(Product.category == filters["category"])

        results = session.exec(statement).all()
        return list(results)


# Tool 2.2: Get Product Details
def get_product_details(product_id: str) -> Optional[Product]:
    """
    Get complete product information

    Args:
        product_id: Product ID (e.g., "p1")

    Returns:
        Product object or None if not found
    """
    return db.get_by_id(Product, product_id)


# Tool 2.3: Get Customer Purchase History
def get_customer_purchase_history(user_id: str, limit: int = 10) -> List[Dict]:
    """
    Analyze customer's past purchases for personalization

    Args:
        user_id: Customer ID
        limit: Max number of past orders to fetch

    Returns:
        List of purchased product details
    """
    with db.get_session() as session:
        statement = (
            select(Product, OrderItem)
            .join(OrderItem, Product.id == OrderItem.product_id)
            .join(Order, OrderItem.order_id == Order.id)
            .where(Order.user_id == user_id)
            .limit(limit)
        )

        results = session.exec(statement).all()

        # Format results
        history = []
        for product, order_item in results:
            history.append(
                {
                    "product_id": product.id,
                    "product_name": product.name,
                    "quantity": order_item.quantity,
                    "price_paid": order_item.price,
                }
            )

        return history


# Tool 2.4: Get Similar Products
def get_similar_products(product_id: str, limit: int = 5) -> List[Product]:
    """
    Find similar products based on tags/category

    Args:
        product_id: Reference product ID
        limit: Max similar products to return

    Returns:
        List of similar products
    """
    # Get reference product
    ref_product = db.get_by_id(Product, product_id)
    if not ref_product:
        return []

    # Extract tags
    ref_tags = set(ref_product.tags.split(",") if ref_product.tags else [])

    with db.get_session() as session:
        # Get products with matching tags (excluding the reference product)
        statement = select(Product).where(Product.id != product_id)
        all_products = session.exec(statement).all()

        # Score by tag overlap
        scored_products = []
        for product in all_products:
            product_tags = set(product.tags.split(",") if product.tags else [])
            overlap = len(ref_tags & product_tags)
            if overlap > 0:
                scored_products.append((overlap, product))

        # Sort by score and return top N
        scored_products.sort(key=lambda x: x[0], reverse=True)
        return [p for _, p in scored_products[:limit]]


# Tool 2.5: Get Bundle Suggestions
def get_bundle_suggestions(product_ids: List[str]) -> List[Dict]:
    """
    Suggest complementary products to complete the look

    Args:
        product_ids: List of products in cart

    Returns:
        List of bundle suggestions
    """
    # Simple rule-based bundles
    bundles = [
        {
            "bundle_name": "Complete Corporate Look",
            "trigger_tags": {"suit", "formal"},
            "suggest_tags": {"shirt", "shoes", "formal"},
            "discount": 10,
        },
        {
            "bundle_name": "Casual Weekend",
            "trigger_tags": {"casual", "denim"},
            "suggest_tags": {"casual", "trousers"},
            "discount": 5,
        },
    ]

    # Get cart products
    cart_products = [db.get_by_id(Product, pid) for pid in product_ids]
    cart_tags = set()
    for p in cart_products:
        if p and p.tags:
            cart_tags.update(p.tags.split(","))

    # Find matching bundles
    suggestions = []
    for bundle in bundles:
        if cart_tags & bundle["trigger_tags"]:
            # Find products matching suggest_tags
            with db.get_session() as session:
                statement = select(Product).where(
                    and_(
                        ~Product.id.in_(product_ids),  # Not already in cart
                        Product.stock > 0,
                    )
                )
                products = session.exec(statement).all()

                # Filter by suggested tags
                matching_products = []
                for p in products:
                    p_tags = set(p.tags.split(",") if p.tags else [])
                    if p_tags & bundle["suggest_tags"]:
                        matching_products.append(
                            {"id": p.id, "name": p.name, "price": p.price}
                        )

                if matching_products:
                    suggestions.append(
                        {
                            "bundle_name": bundle["bundle_name"],
                            "products": matching_products[:3],
                            "discount": bundle["discount"],
                        }
                    )

    return suggestions


# Tool 2.6: Get Trending Products
def get_trending_products(
    category: Optional[str] = None, limit: int = 10
) -> List[Product]:
    """
    Get best-selling/trending products (fallback when search fails)

    Args:
        category: Optional category filter
        limit: Max products to return

    Returns:
        List of trending products (sorted by stock descending as proxy for popularity)
    """
    with db.get_session() as session:
        statement = select(Product).where(Product.stock > 0)

        if category:
            statement = statement.where(Product.category == category)

        # Sort by stock (products with more stock = more popular in our mock)
        statement = statement.order_by(Product.stock.desc()).limit(limit)

        results = session.exec(statement).all()
        return list(results)
