# tools/support_tools.py
"""
Support Agent Tools - Order tracking, returns, and customer service
6 tools total
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import uuid
from datetime import datetime, timezone
from typing import Dict, List, Optional

from sqlmodel import select

from database import db
from models import Order, Refund, ReturnRequest, Shipment, SupportTicket


# Tool 7.1: Track Order
def track_order(order_id: str) -> Dict:
    """
    Get real-time order status and tracking

    Args:
        order_id: Order ID

    Returns:
        Dict with order status and timeline
    """
    order = db.get_by_id(Order, order_id)

    if not order:
        return {"found": False, "error": "Order not found"}

    # Get shipment info if exists
    with db.get_session() as session:
        statement = select(Shipment).where(Shipment.order_id == order_id)
        shipment = session.exec(statement).first()

    result = {
        "found": True,
        "order_id": order_id,
        "status": order.status,
        "total_amount": order.total_amount,
        "created_at": order.created_at.isoformat(),
    }

    if shipment:
        result["tracking_number"] = shipment.tracking_number
        result["carrier"] = shipment.carrier
        result["shipment_status"] = shipment.status
        result["estimated_delivery"] = (
            shipment.estimated_delivery.isoformat()
            if shipment.estimated_delivery
            else None
        )

    if order.delivery_slot:
        result["delivery_slot"] = order.delivery_slot

    # Mock tracking timeline
    timeline = [
        {
            "status": "CONFIRMED",
            "timestamp": order.created_at.isoformat(),
            "message": "Order confirmed",
        }
    ]

    if order.status in ["PROCESSING", "SHIPPED", "DELIVERED"]:
        timeline.append({"status": "PROCESSING", "message": "Order is being prepared"})

    if order.status in ["SHIPPED", "DELIVERED"]:
        timeline.append({"status": "SHIPPED", "message": "Order shipped"})

    if order.status == "DELIVERED":
        timeline.append({"status": "DELIVERED", "message": "Order delivered"})

    result["timeline"] = timeline

    return result


# Tool 7.2: Cancel Order
def cancel_order(order_id: str, reason: Optional[str] = None) -> Dict:
    """
    Cancel order before shipment

    Args:
        order_id: Order ID
        reason: Cancellation reason

    Returns:
        Dict with cancellation status
    """
    order = db.get_by_id(Order, order_id)

    if not order:
        return {"success": False, "error": "Order not found"}

    # Check if order can be cancelled
    if order.status in ["SHIPPED", "DELIVERED"]:
        return {
            "success": False,
            "error": f"Cannot cancel order with status: {order.status}. Please initiate a return instead.",
        }

    # Update order status
    order.status = "CANCELLED"
    db.update(order)

    return {
        "success": True,
        "order_id": order_id,
        "status": "CANCELLED",
        "refund_amount": order.total_amount,
        "refund_eta": "5-7 business days",
        "message": f"Order {order_id} cancelled successfully. Refund of ₹{order.total_amount} initiated.",
    }


# Tool 7.3: Initiate Return
def initiate_return(
    order_id: str, product_id: str, reason: str, refund_amount: float
) -> Dict:
    """
    Start return process for delivered items

    Args:
        order_id: Order ID
        product_id: Product ID to return
        reason: Return reason
        refund_amount: Amount to refund

    Returns:
        Dict with return request details
    """
    order = db.get_by_id(Order, order_id)

    if not order:
        return {"success": False, "error": "Order not found"}

    if order.status != "DELIVERED":
        return {
            "success": False,
            "error": "Returns are only available for delivered orders",
        }

    # Create return request
    return_id = f"RET_{uuid.uuid4().hex[:8].upper()}"

    return_request = ReturnRequest(
        id=return_id,
        order_id=order_id,
        product_id=product_id,
        reason=reason,
        status="PENDING",
        refund_amount=refund_amount,
    )
    db.add(return_request)

    return {
        "success": True,
        "return_id": return_id,
        "status": "PENDING",
        "refund_amount": refund_amount,
        "message": "Return request submitted. We'll review and approve within 24 hours.",
        "next_steps": "Pack the item securely. Pickup will be scheduled after approval.",
    }


# Tool 7.4: Check Return Status
def check_return_status(return_id: str) -> Dict:
    """
    Get return request details

    Args:
        return_id: Return request ID

    Returns:
        Dict with return status
    """
    return_request = db.get_by_id(ReturnRequest, return_id)

    if not return_request:
        return {"found": False, "error": "Return request not found"}

    return {
        "found": True,
        "return_id": return_id,
        "order_id": return_request.order_id,
        "product_id": return_request.product_id,
        "status": return_request.status,
        "reason": return_request.reason,
        "refund_amount": return_request.refund_amount,
        "created_at": return_request.created_at.isoformat(),
        "approved_at": return_request.approved_at.isoformat()
        if return_request.approved_at
        else None,
    }


# Tool 7.5: Create Support Ticket
def create_support_ticket(
    user_id: str,
    category: str,
    subject: str,
    description: str,
    order_id: Optional[str] = None,
) -> Dict:
    """
    Raise customer service issue

    Args:
        user_id: Customer ID
        category: DELIVERY, RETURN, PAYMENT, GENERAL
        subject: Ticket subject
        description: Issue description
        order_id: Related order ID (optional)

    Returns:
        Dict with ticket details
    """
    ticket_id = f"TKT_{uuid.uuid4().hex[:8].upper()}"

    # Determine priority based on keywords
    priority = "MEDIUM"
    if any(word in description.lower() for word in ["urgent", "asap", "immediately"]):
        priority = "HIGH"
    elif any(
        word in description.lower() for word in ["query", "question", "information"]
    ):
        priority = "LOW"

    ticket = SupportTicket(
        id=ticket_id,
        user_id=user_id,
        order_id=order_id,
        category=category,
        status="OPEN",
        priority=priority,
        subject=subject,
        description=description,
    )
    db.add(ticket)

    # Mock response time based on priority
    response_eta = {"HIGH": "2-4 hours", "MEDIUM": "12-24 hours", "LOW": "24-48 hours"}

    return {
        "success": True,
        "ticket_id": ticket_id,
        "status": "OPEN",
        "priority": priority,
        "response_eta": response_eta[priority],
        "message": f"Support ticket {ticket_id} created. Our team will respond within {response_eta[priority]}.",
    }


# Tool 7.6: Get Ticket Status
def get_ticket_status(ticket_id: str) -> Dict:
    """
    Check support ticket progress

    Args:
        ticket_id: Ticket ID

    Returns:
        Dict with ticket details
    """
    ticket = db.get_by_id(SupportTicket, ticket_id)

    if not ticket:
        return {"found": False, "error": "Ticket not found"}

    return {
        "found": True,
        "ticket_id": ticket_id,
        "category": ticket.category,
        "subject": ticket.subject,
        "status": ticket.status,
        "priority": ticket.priority,
        "created_at": ticket.created_at.isoformat(),
        "resolved_at": ticket.resolved_at.isoformat() if ticket.resolved_at else None,
        "order_id": ticket.order_id,
    }


# Tool 7.7: Get FAQ Answer
def get_faq_answer(question: str, category: Optional[str] = None) -> Dict:
    """
    Search knowledge base for answers to common questions

    Args:
        question: Customer question
        category: Optional category filter (RETURN, SHIPPING, PAYMENT, PRODUCT, GENERAL)

    Returns:
        Dict with answer and related info
    """

    # Knowledge base organized by category and keywords
    knowledge_base = {
        "return": {
            "keywords": ["return", "refund", "exchange", "send back"],
            "faqs": [
                {
                    "question": "What is your return policy?",
                    "answer": "Returns accepted within 30 days of delivery. Item must be unused with original tags intact. Refund processed within 5-7 business days.",
                    "related_action": "initiate_return",
                },
                {
                    "question": "How do I return an item?",
                    "answer": "Go to My Orders → Select the item → Click 'Initiate Return' → Choose reason → Schedule pickup. Our team will collect the item from your address.",
                    "related_action": "initiate_return",
                },
                {
                    "question": "When will I get my refund?",
                    "answer": "Refunds are processed within 5-7 business days after the returned item passes quality check. Amount will be credited to your original payment method.",
                    "related_action": "check_return_status",
                },
            ],
        },
        "shipping": {
            "keywords": ["delivery", "shipping", "track", "when will", "eta", "arrive"],
            "faqs": [
                {
                    "question": "How long does delivery take?",
                    "answer": "Standard delivery: 3-5 business days. Express delivery: 1-2 business days. Delivery time may vary based on location.",
                    "related_action": "track_order",
                },
                {
                    "question": "What are the shipping charges?",
                    "answer": "Free shipping on all orders above ₹2000. Below ₹2000, shipping charges of ₹100 apply.",
                    "related_action": "calculate_order_total",
                },
                {
                    "question": "How can I track my order?",
                    "answer": "Use the tracking number in your order confirmation email or check 'My Orders' section. Real-time updates are available once the order is shipped.",
                    "related_action": "track_order",
                },
                {
                    "question": "Can I change delivery address?",
                    "answer": "Address can be changed before the order is shipped. Go to My Orders and update delivery details. Contact support if already shipped.",
                    "related_action": "create_support_ticket",
                },
            ],
        },
        "payment": {
            "keywords": [
                "payment",
                "pay",
                "card",
                "upi",
                "wallet",
                "failed",
                "declined",
            ],
            "faqs": [
                {
                    "question": "What payment methods do you accept?",
                    "answer": "We accept Credit/Debit Cards (Visa, Mastercard, Rupay), UPI, Wallets (Paytm, PhonePe, GPay), Net Banking, and Cash on Delivery.",
                    "related_action": "save_payment_method",
                },
                {
                    "question": "My payment failed, what should I do?",
                    "answer": "If payment fails, the amount will be refunded within 24 hours. Please retry with a different payment method or card. Check if your bank has declined the transaction.",
                    "related_action": "retry_payment",
                },
                {
                    "question": "Is Cash on Delivery available?",
                    "answer": "Yes, COD is available for orders below ₹50,000. Additional COD charges of ₹50 may apply.",
                    "related_action": "calculate_order_total",
                },
                {
                    "question": "Is my payment information secure?",
                    "answer": "Yes, we use industry-standard encryption (SSL/TLS). Card details are never stored on our servers. All payments are processed through certified payment gateways.",
                    "related_action": None,
                },
            ],
        },
        "product": {
            "keywords": [
                "size",
                "color",
                "material",
                "available",
                "stock",
                "specifications",
            ],
            "faqs": [
                {
                    "question": "How do I know my size?",
                    "answer": "Check our size guide on product pages. Measurements are in inches/cm. For assistance, contact our style experts via chat.",
                    "related_action": "create_support_ticket",
                },
                {
                    "question": "Is the product available in other colors?",
                    "answer": "Check product page for all available color options. Use 'Notify Me' if your preferred color is out of stock.",
                    "related_action": "get_similar_products",
                },
                {
                    "question": "When will out of stock items be available?",
                    "answer": "Restock dates vary. Click 'Notify Me' on the product page to get an alert when it's back in stock.",
                    "related_action": "check_stock",
                },
            ],
        },
        "loyalty": {
            "keywords": ["points", "rewards", "coupon", "discount", "offer", "tier"],
            "faqs": [
                {
                    "question": "How do loyalty points work?",
                    "answer": "Earn 1 point for every ₹100 spent. 100 points = ₹100 discount. Points valid for 1 year. Gold tier members earn 1.5x points.",
                    "related_action": "get_loyalty_points",
                },
                {
                    "question": "How do I redeem loyalty points?",
                    "answer": "At checkout, select 'Use Loyalty Points'. Enter points to redeem (minimum 100 points). Discount applied instantly.",
                    "related_action": "apply_loyalty_points",
                },
                {
                    "question": "Can I use multiple coupons?",
                    "answer": "Only one coupon can be applied per order. However, you can combine coupons with loyalty points for maximum savings.",
                    "related_action": "validate_coupon",
                },
            ],
        },
        "general": {
            "keywords": [
                "contact",
                "support",
                "help",
                "customer service",
                "store",
                "hours",
            ],
            "faqs": [
                {
                    "question": "How can I contact customer support?",
                    "answer": "Chat: Available 24/7 on website. Email: support@abfrl.com. Phone: 1800-123-4567 (9 AM - 9 PM). Response within 24 hours.",
                    "related_action": "create_support_ticket",
                },
                {
                    "question": "Where are your stores located?",
                    "answer": "We have stores in major cities across India. Use our store locator to find the nearest store with product availability.",
                    "related_action": "get_nearby_stores",
                },
                {
                    "question": "Can I try products in store before buying?",
                    "answer": "Yes! Reserve online and try in-store. Click 'Check Store Availability' on product page to reserve for in-store trial.",
                    "related_action": "reserve_store_pickup",
                },
            ],
        },
    }

    question_lower = question.lower()

    # If category specified, search only that category
    if category:
        category_lower = category.lower()
        for cat_key, cat_data in knowledge_base.items():
            if cat_key == category_lower or category_lower in cat_key:
                return _search_in_category(question_lower, cat_key, cat_data)

    # Search all categories by keyword matching
    best_match = None
    best_score = 0

    for cat_key, cat_data in knowledge_base.items():
        # Check if question contains category keywords
        keyword_matches = sum(1 for kw in cat_data["keywords"] if kw in question_lower)

        if keyword_matches > 0:
            # Search within this category
            for faq in cat_data["faqs"]:
                # Calculate relevance score
                faq_keywords = faq["question"].lower().split()
                question_keywords = question_lower.split()

                matches = sum(1 for word in question_keywords if word in faq_keywords)
                score = matches + keyword_matches

                if score > best_score:
                    best_score = score
                    best_match = {
                        "found": True,
                        "question": faq["question"],
                        "answer": faq["answer"],
                        "category": cat_key.upper(),
                        "related_action": faq["related_action"],
                        "confidence": min(score * 20, 100),  # Convert to percentage
                    }

    if best_match and best_score >= 2:  # Minimum 2 keyword matches
        return best_match

    # No good match found
    return {
        "found": False,
        "question": question,
        "answer": "I don't have specific information about that. Would you like me to create a support ticket for personalized assistance?",
        "category": "GENERAL",
        "related_action": "create_support_ticket",
        "confidence": 0,
    }


def _search_in_category(
    question_lower: str, category: str, category_data: Dict
) -> Dict:
    """Helper function to search within a specific category"""
    best_match = None
    best_score = 0

    for faq in category_data["faqs"]:
        faq_keywords = faq["question"].lower().split()
        question_keywords = question_lower.split()

        matches = sum(1 for word in question_keywords if word in faq_keywords)

        if matches > best_score:
            best_score = matches
            best_match = faq

    if best_match:
        return {
            "found": True,
            "question": best_match["question"],
            "answer": best_match["answer"],
            "category": category.upper(),
            "related_action": best_match["related_action"],
            "confidence": min(best_score * 25, 100),
        }

    return {
        "found": False,
        "question": question_lower,
        "answer": f"No specific answer found in {category.upper()} category. Please contact support.",
        "category": category.upper(),
        "related_action": "create_support_ticket",
        "confidence": 0,
    }
