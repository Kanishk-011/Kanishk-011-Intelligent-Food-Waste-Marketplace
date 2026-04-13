"""
Payment Pydantic Schemas — Request/Response models for payment processing.
"""

from datetime import datetime
from pydantic import BaseModel
from app.models import PaymentStatus


class PaymentOrderResponse(BaseModel):
    """Response when creating a payment order."""
    order_id: str
    listing_id: int
    amount: float
    vendor_share: float
    platform_fee: float
    currency: str = "INR"
    payment_methods: list[str]
    checkout_url: str
    message: str


class PaymentConfirmRequest(BaseModel):
    """Simulated webhook/confirmation payload."""
    razorpay_order_id: str | None = None
    razorpay_payment_id: str | None = None
    razorpay_signature: str | None = None
    payment_method: str = "upi"  # upi, card, netbanking, wallet


class PaymentConfirmResponse(BaseModel):
    """Response after payment confirmation."""
    payment_id: int
    status: PaymentStatus
    amount: float
    vendor_share: float
    platform_fee: float
    payment_method: str
    qr_code: str | None = None
    claim_id: int | None = None
    message: str


class RefundResponse(BaseModel):
    """Response after refund processing."""
    payment_id: int
    status: PaymentStatus
    refund_amount: float
    message: str


class PaymentBreakdown(BaseModel):
    """Detailed payment breakdown for receipts."""
    subtotal: float
    platform_fee: float
    vendor_receives: float
    total_paid: float
    payment_method: str
    payment_method_display: str
    status: PaymentStatus
