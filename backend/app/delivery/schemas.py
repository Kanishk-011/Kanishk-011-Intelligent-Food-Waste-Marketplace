"""
Delivery Pydantic Schemas — Request/Response models for delivery missions.
"""

from datetime import datetime
from pydantic import BaseModel, Field
from app.models import MissionStatus


class MissionResponse(BaseModel):
    """Delivery mission details."""
    id: int
    claim_id: int
    courier_id: int | None
    status: MissionStatus
    courier_lat: float | None
    courier_lng: float | None
    vendor_lat: float
    vendor_lng: float
    vendor_name: str | None = None
    vendor_address: str | None = None
    consumer_lat: float
    consumer_lng: float
    consumer_name: str | None = None
    product_name: str | None = None
    discount_price: float | None = None
    eta_minutes: float | None
    created_at: datetime
    accepted_at: datetime | None
    picked_up_at: datetime | None
    delivered_at: datetime | None

    model_config = {"from_attributes": True}


class LocationUpdate(BaseModel):
    """Courier GPS position update."""
    lat: float = Field(..., ge=-90, le=90)
    lng: float = Field(..., ge=-180, le=180)
    status: MissionStatus | None = None  # Optional status advancement


class MissionAcceptResponse(BaseModel):
    """Response after accepting a mission."""
    mission_id: int
    status: MissionStatus
    vendor_lat: float
    vendor_lng: float
    vendor_name: str
    consumer_lat: float
    consumer_lng: float
    eta_minutes: float
    message: str
