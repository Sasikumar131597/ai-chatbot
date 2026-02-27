# scripts/init_db.py
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from datetime import date, timedelta

from database import db
from models import (
    Coupon,
    DeliverySlot,
    Inventory,
    LoyaltyAccount,
    PaymentMethod,
    Product,
    Promotion,
    User,
)


def seed_data():
    """Insert demo data"""

    # Demo user
    user = User(id="u1", name="Ajay", email="ajay@example.com", loyalty_points=200)
    db.add(user)

    # Loyalty account
    loyalty = LoyaltyAccount(user_id="u1", points=200, tier="Gold")
    db.add(loyalty)

    # Demo products
    products = [
        Product(
            id="p1",
            name="Navy Blue Slim Fit Suit",
            price=8500,
            stock=15,
            tags="formal,suit,navy,blue",
            description="Premium wool blend suit, perfect for corporate events",
        ),
        Product(
            id="p2",
            name="Beige Casual Chinos",
            price=2500,
            stock=25,
            tags="casual,trousers,beige,chinos",
            description="Comfortable cotton chinos for everyday wear",
        ),
        Product(
            id="p3",
            name="White Formal Shirt",
            price=1500,
            stock=30,
            tags="formal,shirt,white",
            description="Classic white formal shirt, wrinkle-free fabric",
        ),
        Product(
            id="p4",
            name="Black Leather Shoes",
            price=4500,
            stock=12,
            tags="formal,shoes,black,leather",
            description="Genuine leather formal shoes",
        ),
        Product(
            id="p5",
            name="Blue Denim Jacket",
            price=3500,
            stock=8,
            tags="casual,jacket,blue,denim",
            description="Trendy denim jacket with modern fit",
        ),
    ]
    db.add_all(products)

    # Inventory
    inventory = [
        Inventory(product_id="p1", warehouse_stock=10, store_mumbai=3, store_delhi=2),
        Inventory(product_id="p2", warehouse_stock=15, store_mumbai=5, store_delhi=5),
        Inventory(product_id="p3", warehouse_stock=20, store_mumbai=7, store_delhi=3),
        Inventory(product_id="p4", warehouse_stock=8, store_mumbai=2, store_delhi=2),
        Inventory(product_id="p5", warehouse_stock=5, store_mumbai=2, store_delhi=1),
    ]
    db.add_all(inventory)

    # Coupons
    coupons = [
        Coupon(
            code="WELCOME10",
            discount_type="PERCENTAGE",
            discount_value=10,
            min_cart_value=1000,
            max_discount=500,
            expiry_date=date.today() + timedelta(days=30),
            usage_limit=100,
        ),
        Coupon(
            code="FLAT500",
            discount_type="FIXED",
            discount_value=500,
            min_cart_value=2000,
            max_discount=500,
            expiry_date=date.today() + timedelta(days=15),
            usage_limit=50,
        ),
        Coupon(
            code="BIGDEAL20",
            discount_type="PERCENTAGE",
            discount_value=20,
            min_cart_value=5000,
            max_discount=2000,
            expiry_date=date.today() + timedelta(days=7),
            usage_limit=25,
        ),
    ]
    db.add_all(coupons)

    # Promotions
    promotions = [
        Promotion(
            id="promo1",
            name="Buy 2 Get 1 Free - Shirts",
            description="Buy any 2 shirts and get 1 shirt free",
            promotion_type="BOGO",
            rules='{"category": "shirt", "buy_quantity": 2, "free_quantity": 1}',
            start_date=date.today(),
            end_date=date.today() + timedelta(days=30),
            active=True,
        ),
        Promotion(
            id="promo2",
            name="Festive Season Sale",
            description="Extra 15% off on all products",
            promotion_type="SEASONAL",
            rules='{"discount_percentage": 15, "max_discount": 3000}',
            start_date=date.today(),
            end_date=date.today() + timedelta(days=10),
            active=True,
        ),
    ]
    db.add_all(promotions)

    payment_methods = [
        PaymentMethod(
            id="pm_card_1",
            user_id="u1",
            method_type="CARD",
            last_four="4242",
            provider="Visa",
            is_default=True,
        ),
        PaymentMethod(
            id="pm_upi_1",
            user_id="u1",
            method_type="UPI",
            provider="GPay",
            is_default=False,
        ),
    ]
    db.add_all(payment_methods)
    today = date.today()
    slots_data = []

    for day_offset in range(7):  # Next 7 days
        slot_date = today + timedelta(days=day_offset)
        for slot_time in ["10:00-12:00", "14:00-16:00", "18:00-20:00"]:
            slots_data.append(
                DeliverySlot(
                    pincode="400001",  # Mumbai
                    date=slot_date,
                    slot=slot_time,
                    capacity=10,
                    booked=0,
                )
            )

    db.add_all(slots_data)

    print("✅ Demo data inserted successfully!")


def main():
    print("🚀 Initializing database...")

    # Create tables
    db.create_tables()

    # Seed data
    seed_data()

    print("\n✅ Database setup complete!")
    print(f"📍 Location: data/retail.db")


if __name__ == "__main__":
    main()
