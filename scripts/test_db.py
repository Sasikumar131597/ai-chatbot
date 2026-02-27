# scripts/test_db.py
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from database import db
from models import Product, User

# Test: Get all products
products = db.get_all(Product)
print(f"\n✅ Found {len(products)} products:")
for p in products:
    print(f"  - {p.name}: ₹{p.price}")

# Test: Get user by ID
user = db.get_by_id(User, "u1")
print(f"\n✅ User: {user.name} (Points: {user.loyalty_points})")
