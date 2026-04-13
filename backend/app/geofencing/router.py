"""
Geofencing Router — Proximity detection, nearby deals, and admin heatmap.
"""

from typing import Annotated
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models import User
from app.geofencing.service import get_nearby_deals, check_zone_entry, generate_heatmap_data, HIGH_SURPLUS_ZONES

router = APIRouter(prefix="/geofencing", tags=["Geofencing & Proximity"])


@router.get("/nearby-deals")
async def nearby_deals(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    lat: float = Query(..., ge=-90, le=90),
    lng: float = Query(..., ge=-180, le=180),
    radius_km: float = Query(default=0.5, ge=0.1, le=5.0),
):
    """
    Get nearby deals for push notification payloads.
    Returns listings within the specified radius with notification-ready data.
    """
    deals = await get_nearby_deals(db, lat, lng, radius_km)
    zone = check_zone_entry(lat, lng)

    return {
        "deals": deals,
        "deal_count": len(deals),
        "zone": zone,  # Which High Surplus Zone the user is in, if any
        "notification": {
            "title": f"🔥 {len(deals)} deals near you!" if deals else "No nearby deals",
            "body": deals[0]["body"] if deals else "Check back soon for new surplus listings!",
        } if deals else None,
    }


@router.get("/check-zone")
async def check_current_zone(
    current_user: Annotated[User, Depends(get_current_user)],
    lat: float = Query(..., ge=-90, le=90),
    lng: float = Query(..., ge=-180, le=180),
):
    """
    Check if the user is inside a High Surplus Zone.
    Used by the frontend for background geofencing alerts.
    """
    zone = check_zone_entry(lat, lng)
    return {
        "in_zone": zone is not None,
        "zone": zone,
    }


@router.get("/zones")
async def get_all_zones(
    current_user: Annotated[User, Depends(get_current_user)],
):
    """Get all registered High Surplus Zones across Rajasthan."""
    return {
        "zones": HIGH_SURPLUS_ZONES,
        "total": len(HIGH_SURPLUS_ZONES),
    }


@router.get("/heatmap")
async def get_heatmap(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """
    Generate heatmap data showing food waste activity across Rajasthan.
    Includes vendor points, city summaries, and zone overlays.
    For admin dashboard visualization.
    """
    return await generate_heatmap_data(db)
