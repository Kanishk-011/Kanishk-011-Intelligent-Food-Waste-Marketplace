"""
Listings Pydantic Schemas — Request/Response models for marketplace listings.
"""

from datetime import datetime
from pydantic import BaseModel, Field
from app.models import ListingStatus


class ListingCreate(BaseModel):
    """Request to create a new surplus listing (One-Tap List)."""
    product_id: int
    predicted_surplus: float
    discount_percent: float = Field(default=50.0, ge=10.0, le=90.0)
    weight_kg: float = Field(default=1.0, ge=0.1)
    description: str | None = None
    expires_in_hours: int = Field(default=6, ge=1, le=24)


class ListingResponse(BaseModel):
    """Listing details for API responses."""
    id: int
    product_id: int
    product_name: str
    vendor_id: int
    vendor_name: str
    vendor_lat: float
    vendor_lng: float
    predicted_surplus: float
    original_price: float
    discount_price: float
    current_dynamic_price: float | None = None  # Time-decay price
    urgency_badge: str | None = None  # "dropping_soon", "final_price", "last_chance"
    time_remaining: dict | None = None  # {hours, minutes, seconds, display}
    weight_kg: float
    status: ListingStatus
    description: str | None
    created_at: datetime
    expires_at: datetime
    distance_km: float | None = None  # Populated in browse endpoint
    has_delivery: bool = False  # Whether delivery is available

    model_config = {"from_attributes": True}


class BrowseQuery(BaseModel):
    """Query parameters for browsing listings."""
    lat: float = Field(..., ge=-90, le=90)
    lng: float = Field(..., ge=-180, le=180)
    radius_km: float = Field(default=5.0, ge=0.5, le=50.0)
    limit: int = Field(default=20, ge=1, le=100)
