# tools/__init__.py
from .fulfillment_tools import (
    book_delivery_slot,
    create_order,
    decrement_inventory,
    generate_shipping_label,
    get_delivery_slots,
    reserve_store_pickup,
)
from .inventory_tools import (
    check_stock,
    get_delivery_eta,
    get_nearby_stores,
    release_reservation,
    reserve_stock,
)
from .loyalty_tools import (
    apply_coupon,
    apply_loyalty_points,
    get_active_promotions,
    get_loyalty_points,
    validate_coupon,
)
from .payment_tools import (
    calculate_order_total,
    process_payment,
    refund_payment,
    retry_payment,
    save_payment_method,
    validate_payment_method,
)
from .recommendation_tools import (
    get_bundle_suggestions,
    get_customer_purchase_history,
    get_product_details,
    get_similar_products,
    get_trending_products,
    search_products,
)
from .session_tools import (
    add_to_cart,
    create_session,
    get_cart,
    get_session,
    update_session_state,
)
from .support_tools import (
    cancel_order,
    check_return_status,
    create_support_ticket,
    get_faq_answer,  # NEW
    get_ticket_status,
    initiate_return,
    track_order,
)

__all__ = [
    # Recommendation tools (6)
    "search_products",
    "get_product_details",
    "get_customer_purchase_history",
    "get_similar_products",
    "get_bundle_suggestions",
    "get_trending_products",
    # Inventory tools (5)
    "check_stock",
    "reserve_stock",
    "release_reservation",
    "get_nearby_stores",
    "get_delivery_eta",
    # Loyalty tools (5)
    "get_loyalty_points",
    "apply_loyalty_points",
    "validate_coupon",
    "apply_coupon",
    "get_active_promotions",
    # Payment tools (6)
    "calculate_order_total",
    "validate_payment_method",
    "process_payment",
    "retry_payment",
    "refund_payment",
    "save_payment_method",
    # Fulfillment tools (6)
    "create_order",
    "get_delivery_slots",
    "book_delivery_slot",
    "reserve_store_pickup",
    "decrement_inventory",
    "generate_shipping_label",
    # Support tools (7) - UPDATED
    "track_order",
    "cancel_order",
    "initiate_return",
    "check_return_status",
    "create_support_ticket",
    "get_ticket_status",
    "get_faq_answer",  # NEW
    # Session tools (5)
    "create_session",
    "get_session",
    "update_session_state",
    "add_to_cart",
    "get_cart",
]
