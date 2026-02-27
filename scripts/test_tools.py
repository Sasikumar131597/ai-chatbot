# scripts/test_tools.py
"""Test all recommendation tools"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

# Add these imports at the top
from tools import (
    # New inventory tools
    check_stock,
    get_bundle_suggestions,
    get_customer_purchase_history,
    get_delivery_eta,
    get_nearby_stores,
    get_product_details,
    get_similar_products,
    get_trending_products,
    release_reservation,
    reserve_stock,
    search_products,
)


def test_search_products():
    print("\n" + "=" * 60)
    print("TEST 1: Search Products")
    print("=" * 60)

    # Test 1: Basic search
    results = search_products("blue")
    print(f"\n✅ Search 'blue': Found {len(results)} products")
    for p in results:
        print(f"   - {p.name} (₹{p.price})")

    # Test 2: Search with filters
    results = search_products("shirt", {"price_max": 2000})
    print(f"\n✅ Search 'shirt' under ₹2000: Found {len(results)} products")
    for p in results:
        print(f"   - {p.name} (₹{p.price})")


def test_get_product_details():
    print("\n" + "=" * 60)
    print("TEST 2: Get Product Details")
    print("=" * 60)

    product = get_product_details("p1")
    if product:
        print(f"\n✅ Product p1:")
        print(f"   Name: {product.name}")
        print(f"   Price: ₹{product.price}")
        print(f"   Stock: {product.stock}")
        print(f"   Tags: {product.tags}")
        print(f"   Description: {product.description}")


def test_get_similar_products():
    print("\n" + "=" * 60)
    print("TEST 3: Get Similar Products")
    print("=" * 60)

    similar = get_similar_products("p1", limit=3)
    print(f"\n✅ Similar to 'Navy Blue Slim Fit Suit': Found {len(similar)} products")
    for p in similar:
        print(f"   - {p.name} (Tags: {p.tags})")


def test_get_bundle_suggestions():
    print("\n" + "=" * 60)
    print("TEST 4: Get Bundle Suggestions")
    print("=" * 60)

    bundles = get_bundle_suggestions(["p1"])  # Cart has suit
    print(f"\n✅ Bundle suggestions for cart with suit: {len(bundles)} bundles")
    for bundle in bundles:
        print(f"\n   Bundle: {bundle['bundle_name']} ({bundle['discount']}% off)")
        for product in bundle["products"]:
            print(f"      - {product['name']} (₹{product['price']})")


def test_get_trending_products():
    print("\n" + "=" * 60)
    print("TEST 5: Get Trending Products")
    print("=" * 60)

    trending = get_trending_products(limit=5)
    print(f"\n✅ Top 5 trending products:")
    for p in trending:
        print(f"   - {p.name} (Stock: {p.stock})")


def test_purchase_history():
    print("\n" + "=" * 60)
    print("TEST 6: Get Purchase History")
    print("=" * 60)

    history = get_customer_purchase_history("u1")
    if history:
        print(f"\n✅ User u1 purchase history: {len(history)} orders")
        for item in history:
            print(f"   - {item['product_name']} (Qty: {item['quantity']})")
    else:
        print("\n⚠️  No purchase history found (expected for new user)")


if __name__ == "__main__":
    print("\n🧪 Testing Recommendation Tools")
    print("=" * 60)

    test_search_products()
    test_get_product_details()
    test_get_similar_products()
    test_get_bundle_suggestions()
    test_get_trending_products()
    test_purchase_history()

    print("\n" + "=" * 60)
    print("✅ All tests completed!")
    print("=" * 60)

# Add these test functions before if __name__ == "__main__":


def test_check_stock():
    print("\n" + "=" * 60)
    print("TEST 7: Check Stock")
    print("=" * 60)

    stock = check_stock("p1")
    print(f"\n✅ Stock for Navy Blue Suit (p1):")
    print(f"   Warehouse: {stock['warehouse_stock']}")
    print(f"   Mumbai Store: {stock['store_mumbai']}")
    print(f"   Delhi Store: {stock['store_delhi']}")
    print(f"   Total: {stock['total_available']}")


def test_reserve_stock():
    print("\n" + "=" * 60)
    print("TEST 8: Reserve Stock")
    print("=" * 60)

    reservation = reserve_stock("p1", quantity=2, session_id="test_session_123")
    if reservation["success"]:
        print(f"\n✅ Stock reserved:")
        print(f"   Reservation ID: {reservation['reservation_id']}")
        print(f"   Expires at: {reservation['expires_at']}")

        # Test release
        release = release_reservation(reservation["reservation_id"])
        if release["success"]:
            print(f"\n✅ Reservation released successfully")
    else:
        print(f"\n❌ Reservation failed: {reservation['error']}")


def test_get_nearby_stores():
    print("\n" + "=" * 60)
    print("TEST 9: Get Nearby Stores")
    print("=" * 60)

    # Mumbai user location
    user_loc = {"lat": 19.0760, "lon": 72.8777}
    stores = get_nearby_stores("p1", user_location=user_loc)

    print(f"\n✅ Stores with stock for Navy Blue Suit: {len(stores)} stores")
    for store in stores:
        print(f"\n   {store['name']}")
        print(f"   Stock: {store['stock']} units")
        if "distance_km" in store:
            print(f"   Distance: {store['distance_km']} km")


def test_get_delivery_eta():
    print("\n" + "=" * 60)
    print("TEST 10: Get Delivery ETA")
    print("=" * 60)

    # Test Mumbai pincode
    eta = get_delivery_eta("p1", pincode="400001")
    if eta["available"]:
        print(f"\n✅ Delivery to {eta['pincode']} ({eta['zone']}):")
        for option in eta["delivery_options"]:
            charge_text = "Free" if option["charge"] == 0 else f"₹{option['charge']}"
            print(f"   {option['type'].title()}: {option['eta']} ({charge_text})")


# Update the main section
if __name__ == "__main__":
    print("\n🧪 Testing All Tools")
    print("=" * 60)

    # Recommendation tools
    test_search_products()
    test_get_product_details()
    test_get_similar_products()
    test_get_bundle_suggestions()
    test_get_trending_products()
    test_purchase_history()

    # Inventory tools
    test_check_stock()
    test_reserve_stock()
    test_get_nearby_stores()
    test_get_delivery_eta()

    print("\n" + "=" * 60)
    print("✅ All tests completed!")
    print("=" * 60)
