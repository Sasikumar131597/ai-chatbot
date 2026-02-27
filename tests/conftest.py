# tests/conftest.py
"""Pytest configuration and shared fixtures"""

import sys
from pathlib import Path

import pytest

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from database import db
from models import Inventory, Product, User


@pytest.fixture(scope="session")
def test_product_id():
    """Sample product ID for testing"""
    return "p1"


@pytest.fixture(scope="session")
def test_user_id():
    """Sample user ID for testing"""
    return "u1"


@pytest.fixture(scope="session")
def test_session_id():
    """Sample session ID for testing"""
    return "test_session_123"


@pytest.fixture(scope="session")
def test_payment_method_id():
    """Sample payment method ID for testing"""
    return "pm_card_1"


@pytest.fixture(scope="function")
def sample_product():
    """Get a sample product from database"""
    return db.get_by_id(Product, "p1")


@pytest.fixture(scope="function")
def sample_user():
    """Get a sample user from database"""
    return db.get_by_id(User, "u1")


@pytest.fixture(scope="session")
def mumbai_location():
    """Mumbai coordinates for testing"""
    return {"lat": 19.0760, "lon": 72.8777}


@pytest.fixture(scope="session")
def mumbai_pincode():
    """Mumbai pincode for testing"""
    return "400001"
