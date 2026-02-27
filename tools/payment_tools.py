# tools/payment_tools.py
"""
Payment Agent Tools - Transaction processing and payment management
6 tools total
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import random
import uuid
from datetime import datetime, timezone
from typing import Dict, List, Optional

from sqlmodel import select

from database import db
from models import PaymentMethod, Product, Refund, Transaction


# Tool 4.1: Calculate Order Total
def calculate_order_total(
    items: List[Dict], discounts: Optional[List[Dict]] = None
) -> Dict:
    """
    Calculate final order total with taxes and discounts

    Args:
        items: List of {"product_id": "p1", "quantity": 2}
        discounts: Optional list of {"type": "loyalty/coupon", "amount": 100}

    Returns:
        Dict with subtotal, tax, discount, delivery, and total
    """
    subtotal = 0
    item_details = []

    # Calculate subtotal
    for item in items:
        product = db.get_by_id(Product, item["product_id"])
        if not product:
            continue

        quantity = item.get("quantity", 1)
        item_total = product.price * quantity
        subtotal += item_total

        item_details.append(
            {
                "product_id": product.id,
                "name": product.name,
                "price": product.price,
                "quantity": quantity,
                "item_total": item_total,
            }
        )

    # Calculate discounts
    total_discount = 0
    if discounts:
        for discount in discounts:
            total_discount += discount.get("amount", 0)

    # Calculate tax (18% GST on (subtotal - discount))
    taxable_amount = subtotal - total_discount
    tax = round(taxable_amount * 0.18, 2)

    # Delivery charge (free above ₹2000)
    delivery_charge = 0 if subtotal >= 2000 else 100

    # Final total
    total = subtotal - total_discount + tax + delivery_charge

    return {
        "items": item_details,
        "subtotal": round(subtotal, 2),
        "discount": round(total_discount, 2),
        "tax": tax,
        "delivery_charge": delivery_charge,
        "total": round(total, 2),
        "breakdown": f"Subtotal: ₹{subtotal} - Discount: ₹{total_discount} + Tax: ₹{tax} + Delivery: ₹{delivery_charge} = ₹{round(total, 2)}",
    }


# Tool 4.2: Validate Payment Method
def validate_payment_method(method_id: str, user_id: str) -> Dict:
    """
    Check if payment method is valid and belongs to user

    Args:
        method_id: Payment method ID
        user_id: Customer ID

    Returns:
        Dict with validation result
    """
    payment_method = db.get_by_id(PaymentMethod, method_id)

    if not payment_method:
        return {"valid": False, "error": "Payment method not found"}

    if payment_method.user_id != user_id:
        return {"valid": False, "error": "Payment method does not belong to this user"}

    return {
        "valid": True,
        "method_id": method_id,
        "method_type": payment_method.method_type,
        "last_four": payment_method.last_four,
        "provider": payment_method.provider,
        "message": f"{payment_method.provider} {payment_method.method_type} ending in {payment_method.last_four or 'xxxx'}",
    }


# Tool 4.3: Process Payment
def process_payment(amount: float, method_id: str, order_id: str) -> Dict:
    """
    Execute payment transaction (mock Razorpay/Stripe)

    Args:
        amount: Payment amount
        method_id: Payment method ID
        order_id: Order ID

    Returns:
        Dict with transaction status
    """
    # Mock payment gateway call (95% success rate)
    success = random.random() < 0.95

    txn_id = f"txn_{uuid.uuid4().hex[:12]}"
    status = "SUCCESS" if success else "FAILED"

    # Create transaction record
    transaction = Transaction(
        id=txn_id, order_id=order_id, amount=amount, status=status, method=method_id
    )
    db.add(transaction)

    if success:
        return {
            "success": True,
            "transaction_id": txn_id,
            "amount": amount,
            "status": status,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "message": f"Payment of ₹{amount} successful",
        }
    else:
        return {
            "success": False,
            "transaction_id": txn_id,
            "status": status,
            "error": "Payment declined by bank",
            "message": "Please try a different payment method",
        }


# Tool 4.4: Retry Payment
def retry_payment(transaction_id: str) -> Dict:
    """
    Retry failed payment with same details

    Args:
        transaction_id: Original failed transaction ID

    Returns:
        Dict with retry result
    """
    original_txn = db.get_by_id(Transaction, transaction_id)

    if not original_txn:
        return {"success": False, "error": "Transaction not found"}

    if original_txn.status == "SUCCESS":
        return {"success": False, "error": "Transaction already successful"}

    # Retry with slightly better odds (97% success)
    success = random.random() < 0.97

    new_txn_id = f"txn_{uuid.uuid4().hex[:12]}"
    status = "SUCCESS" if success else "FAILED"

    # Create new transaction
    new_transaction = Transaction(
        id=new_txn_id,
        order_id=original_txn.order_id,
        amount=original_txn.amount,
        status=status,
        method=original_txn.method,
    )
    db.add(new_transaction)

    if success:
        return {
            "success": True,
            "transaction_id": new_txn_id,
            "amount": original_txn.amount,
            "status": status,
            "message": "Payment retry successful",
        }
    else:
        return {
            "success": False,
            "transaction_id": new_txn_id,
            "status": status,
            "error": "Payment retry failed",
            "attempts_remaining": 1,  # Allow one more retry
        }


# Tool 4.5: Refund Payment
def refund_payment(
    transaction_id: str, amount: float, reason: Optional[str] = None
) -> Dict:
    """
    Reverse payment for cancellations/returns

    Args:
        transaction_id: Original transaction ID
        amount: Refund amount (can be partial)
        reason: Reason for refund

    Returns:
        Dict with refund details
    """
    transaction = db.get_by_id(Transaction, transaction_id)

    if not transaction:
        return {"success": False, "error": "Transaction not found"}

    if transaction.status != "SUCCESS":
        return {"success": False, "error": "Cannot refund unsuccessful transaction"}

    if amount > transaction.amount:
        return {
            "success": False,
            "error": f"Refund amount (₹{amount}) exceeds transaction amount (₹{transaction.amount})",
        }

    # Create refund record
    refund_id = f"ref_{uuid.uuid4().hex[:8]}"
    refund = Refund(
        id=refund_id,
        transaction_id=transaction_id,
        amount=amount,
        status="PENDING",
        reason=reason,
    )
    db.add(refund)

    # Mock refund processing (instant success)
    refund.status = "PROCESSED"
    refund.processed_at = datetime.now(timezone.utc)
    db.update(refund)

    return {
        "success": True,
        "refund_id": refund_id,
        "transaction_id": transaction_id,
        "amount": amount,
        "status": "PROCESSED",
        "eta_days": 5,  # Mock: 5-7 business days
        "message": f"Refund of ₹{amount} initiated. Will reflect in 5-7 business days",
    }


# Tool 4.6: Save Payment Method
def save_payment_method(
    user_id: str, method_type: str, provider: str, last_four: Optional[str] = None
) -> Dict:
    """
    Store payment method for future use

    Args:
        user_id: Customer ID
        method_type: CARD, UPI, WALLET
        provider: Visa, GPay, etc.
        last_four: Last 4 digits (for cards)

    Returns:
        Dict with saved method details
    """
    # Check if user already has this method as default
    with db.get_session() as session:
        statement = select(PaymentMethod).where(
            PaymentMethod.user_id == user_id, PaymentMethod.is_default == True
        )
        existing_default = session.exec(statement).first()

    method_id = f"pm_{method_type.lower()}_{uuid.uuid4().hex[:6]}"

    # Create new payment method
    payment_method = PaymentMethod(
        id=method_id,
        user_id=user_id,
        method_type=method_type,
        provider=provider,
        last_four=last_four,
        is_default=existing_default is None,  # Set as default if no default exists
    )
    db.add(payment_method)

    return {
        "success": True,
        "method_id": method_id,
        "method_type": method_type,
        "provider": provider,
        "last_four": last_four,
        "is_default": payment_method.is_default,
        "message": f"{provider} {method_type} saved successfully",
    }
