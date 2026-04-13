"""
Claims Pydantic Schemas — Request/Response models for claiming listings.
"""

from datetime import datetime
from pydantic import BaseModel
from app.models import ClaimStatus


class ClaimResponse(BaseModel):
    """Claim result with QR code for pickup."""
    id: int
    listing_id: int
    consumer_id: int
    product_name: str
    vendor_name: str
    vendor_address: str
    discount_price: float
    weight_kg: float
    qr_code: str  # base64 encoded PNG
    status: ClaimStatus
    claimed_at: datetime
    pickup_deadline: datetime

    model_config = {"from_attributes": True}
