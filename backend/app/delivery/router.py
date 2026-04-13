"""
Delivery Router — Courier mission management and GPS tracking.
"""

from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.security import get_current_user
from app.models import User, UserRole, DeliveryMission, MissionStatus, Claim, Listing
from app.delivery.service import (
    get_available_missions,
    accept_mission,
    update_courier_location,
    get_mission_detail,
)
from app.delivery.schemas import LocationUpdate

router = APIRouter(prefix="/delivery", tags=["Delivery & Logistics"])


def require_delivery_partner(current_user: User = Depends(get_current_user)):
    """Dependency: Ensure user is a delivery partner."""
    if current_user.role != UserRole.delivery_partner:
        raise HTTPException(status_code=403, detail="Delivery partner access required")
    return current_user


@router.get("/available-missions")
async def list_available_missions(
    current_user: Annotated[User, Depends(require_delivery_partner)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """List all pending delivery missions available for couriers."""
    return await get_available_missions(db)


@router.post("/accept/{mission_id}")
async def accept_delivery_mission(
    mission_id: int,
    current_user: Annotated[User, Depends(require_delivery_partner)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Accept a delivery mission as a courier."""
    mission = await accept_mission(db, mission_id, current_user)
    listing = mission.claim.listing
    return {
        "mission_id": mission.id,
        "status": mission.status.value,
        "vendor_lat": mission.vendor_lat,
        "vendor_lng": mission.vendor_lng,
        "vendor_name": listing.vendor.business_name,
        "consumer_lat": mission.consumer_lat,
        "consumer_lng": mission.consumer_lng,
        "eta_minutes": mission.eta_minutes,
        "message": f"Mission accepted! Head to {listing.vendor.business_name} to pick up the order.",
    }


@router.patch("/update-location/{mission_id}")
async def update_location(
    mission_id: int,
    data: LocationUpdate,
    current_user: Annotated[User, Depends(require_delivery_partner)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Update courier GPS position and optionally advance mission status."""
    mission = await update_courier_location(
        db, mission_id, current_user,
        lat=data.lat, lng=data.lng,
        new_status=data.status,
    )
    return {
        "mission_id": mission.id,
        "status": mission.status.value,
        "courier_lat": mission.courier_lat,
        "courier_lng": mission.courier_lng,
        "eta_minutes": mission.eta_minutes,
    }


@router.get("/mission/{mission_id}")
async def get_mission(
    mission_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Get mission details. Accessible by courier, consumer, or vendor."""
    detail = await get_mission_detail(db, mission_id)
    if not detail:
        raise HTTPException(status_code=404, detail="Mission not found")
    return detail


@router.get("/my-missions")
async def get_my_missions(
    current_user: Annotated[User, Depends(require_delivery_partner)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Get all missions for the current courier."""
    result = await db.execute(
        select(DeliveryMission)
        .options(
            selectinload(DeliveryMission.claim)
            .selectinload(Claim.listing)
            .selectinload(Listing.vendor),
            selectinload(DeliveryMission.claim)
            .selectinload(Claim.listing)
            .selectinload(Listing.product),
        )
        .where(DeliveryMission.courier_id == current_user.id)
        .order_by(DeliveryMission.created_at.desc())
    )
    missions = result.scalars().all()

    return [
        {
            "id": m.id,
            "status": m.status.value,
            "vendor_name": m.claim.listing.vendor.business_name,
            "product_name": m.claim.listing.product.name,
            "discount_price": m.claim.listing.discount_price,
            "eta_minutes": m.eta_minutes,
            "vendor_lat": m.vendor_lat,
            "vendor_lng": m.vendor_lng,
            "consumer_lat": m.consumer_lat,
            "consumer_lng": m.consumer_lng,
            "courier_lat": m.courier_lat,
            "courier_lng": m.courier_lng,
            "created_at": m.created_at.isoformat() if m.created_at else None,
            "accepted_at": m.accepted_at.isoformat() if m.accepted_at else None,
        }
        for m in missions
    ]


@router.get("/consumer-missions")
async def get_consumer_missions(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Get delivery missions for orders placed by the current consumer."""
    result = await db.execute(
        select(DeliveryMission)
        .options(
            selectinload(DeliveryMission.claim)
            .selectinload(Claim.listing)
            .selectinload(Listing.vendor),
            selectinload(DeliveryMission.claim)
            .selectinload(Claim.listing)
            .selectinload(Listing.product),
            selectinload(DeliveryMission.courier),
        )
        .join(Claim)
        .where(Claim.consumer_id == current_user.id)
        .order_by(DeliveryMission.created_at.desc())
    )
    missions = result.scalars().all()

    return [
        {
            "id": m.id,
            "status": m.status.value,
            "vendor_name": m.claim.listing.vendor.business_name,
            "product_name": m.claim.listing.product.name,
            "discount_price": m.claim.listing.discount_price,
            "eta_minutes": m.eta_minutes,
            "courier_name": m.courier.full_name if m.courier else None,
            "courier_lat": m.courier_lat,
            "courier_lng": m.courier_lng,
            "vendor_lat": m.vendor_lat,
            "vendor_lng": m.vendor_lng,
            "consumer_lat": m.consumer_lat,
            "consumer_lng": m.consumer_lng,
        }
        for m in missions
    ]
