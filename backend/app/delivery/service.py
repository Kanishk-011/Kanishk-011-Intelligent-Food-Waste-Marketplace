"""
Delivery Service — Business logic for delivery missions, ETA calculation.
"""

import math
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from fastapi import HTTPException, status

from app.models import (
    DeliveryMission, Claim, Listing, User, Vendor,
    MissionStatus, ClaimStatus, ListingStatus,
)


def haversine_distance(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Calculate great-circle distance between two points in km."""
    R = 6371.0
    lat1_r, lat2_r = math.radians(lat1), math.radians(lat2)
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1_r) * math.cos(lat2_r) * math.sin(dlng / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c


def calculate_eta(distance_km: float, speed_kmh: float = 25.0) -> float:
    """
    Calculate ETA in minutes based on distance and average speed.
    Default speed: 25 km/h (typical city delivery speed including traffic).
    """
    if distance_km <= 0:
        return 1.0
    return round((distance_km / speed_kmh) * 60, 1)


async def create_mission_for_claim(
    db: AsyncSession,
    claim: Claim,
    listing: Listing,
    consumer: User,
) -> DeliveryMission:
    """Create a delivery mission when a claim is made."""
    mission = DeliveryMission(
        claim_id=claim.id,
        status=MissionStatus.pending,
        vendor_lat=listing.vendor.lat,
        vendor_lng=listing.vendor.lng,
        consumer_lat=consumer.lat or listing.vendor.lat + 0.01,  # fallback offset
        consumer_lng=consumer.lng or listing.vendor.lng + 0.01,
    )
    db.add(mission)
    await db.flush()
    return mission


async def get_available_missions(db: AsyncSession) -> list[dict]:
    """Get all pending missions available for couriers to accept."""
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
        .where(DeliveryMission.status == MissionStatus.pending)
        .order_by(DeliveryMission.created_at.desc())
    )
    missions = result.scalars().all()

    results = []
    for m in missions:
        listing = m.claim.listing
        results.append({
            "id": m.id,
            "claim_id": m.claim_id,
            "vendor_name": listing.vendor.business_name,
            "vendor_address": listing.vendor.address,
            "vendor_lat": m.vendor_lat,
            "vendor_lng": m.vendor_lng,
            "consumer_lat": m.consumer_lat,
            "consumer_lng": m.consumer_lng,
            "product_name": listing.product.name,
            "discount_price": listing.discount_price,
            "created_at": m.created_at.isoformat() if m.created_at else None,
            "total_distance_km": round(
                haversine_distance(m.vendor_lat, m.vendor_lng, m.consumer_lat, m.consumer_lng), 2
            ),
        })
    return results


async def accept_mission(
    db: AsyncSession,
    mission_id: int,
    courier: User,
) -> DeliveryMission:
    """Courier accepts a delivery mission."""
    result = await db.execute(
        select(DeliveryMission)
        .options(
            selectinload(DeliveryMission.claim)
            .selectinload(Claim.listing)
            .selectinload(Listing.vendor),
        )
        .where(DeliveryMission.id == mission_id)
    )
    mission = result.scalar_one_or_none()

    if not mission:
        raise HTTPException(status_code=404, detail="Mission not found")
    if mission.status != MissionStatus.pending:
        raise HTTPException(status_code=409, detail="Mission already accepted")

    mission.courier_id = courier.id
    mission.status = MissionStatus.accepted
    mission.accepted_at = datetime.now(timezone.utc)
    mission.courier_lat = courier.lat
    mission.courier_lng = courier.lng

    # Calculate initial ETA (courier → vendor → consumer)
    dist_to_vendor = haversine_distance(
        courier.lat or mission.vendor_lat,
        courier.lng or mission.vendor_lng,
        mission.vendor_lat,
        mission.vendor_lng,
    )
    dist_to_consumer = haversine_distance(
        mission.vendor_lat, mission.vendor_lng,
        mission.consumer_lat, mission.consumer_lng,
    )
    mission.eta_minutes = calculate_eta(dist_to_vendor + dist_to_consumer)

    await db.flush()
    return mission


async def update_courier_location(
    db: AsyncSession,
    mission_id: int,
    courier: User,
    lat: float,
    lng: float,
    new_status: MissionStatus | None = None,
) -> DeliveryMission:
    """Update courier's GPS position and optionally advance status."""
    result = await db.execute(
        select(DeliveryMission).where(DeliveryMission.id == mission_id)
    )
    mission = result.scalar_one_or_none()

    if not mission:
        raise HTTPException(status_code=404, detail="Mission not found")
    if mission.courier_id != courier.id:
        raise HTTPException(status_code=403, detail="Not your mission")

    mission.courier_lat = lat
    mission.courier_lng = lng

    # Recalculate ETA based on new position
    if mission.status in (MissionStatus.accepted, MissionStatus.picked_up):
        if mission.status == MissionStatus.accepted:
            # ETA to vendor + vendor to consumer
            d1 = haversine_distance(lat, lng, mission.vendor_lat, mission.vendor_lng)
            d2 = haversine_distance(mission.vendor_lat, mission.vendor_lng, mission.consumer_lat, mission.consumer_lng)
            mission.eta_minutes = calculate_eta(d1 + d2)
        elif mission.status in (MissionStatus.picked_up, MissionStatus.in_transit):
            # ETA directly to consumer
            d = haversine_distance(lat, lng, mission.consumer_lat, mission.consumer_lng)
            mission.eta_minutes = calculate_eta(d)

    # Advance status if requested
    if new_status:
        valid_transitions = {
            MissionStatus.accepted: [MissionStatus.picked_up],
            MissionStatus.picked_up: [MissionStatus.in_transit],
            MissionStatus.in_transit: [MissionStatus.delivered],
        }
        allowed = valid_transitions.get(mission.status, [])
        if new_status in allowed:
            mission.status = new_status
            if new_status == MissionStatus.picked_up:
                mission.picked_up_at = datetime.now(timezone.utc)
            elif new_status == MissionStatus.delivered:
                mission.delivered_at = datetime.now(timezone.utc)
                mission.eta_minutes = 0
        else:
            raise HTTPException(
                status_code=400,
                detail=f"Cannot transition from {mission.status.value} to {new_status.value}",
            )

    await db.flush()
    return mission


async def get_mission_detail(db: AsyncSession, mission_id: int) -> dict | None:
    """Get full mission details with vendor/consumer/product info."""
    result = await db.execute(
        select(DeliveryMission)
        .options(
            selectinload(DeliveryMission.claim)
            .selectinload(Claim.listing)
            .selectinload(Listing.vendor),
            selectinload(DeliveryMission.claim)
            .selectinload(Claim.listing)
            .selectinload(Listing.product),
            selectinload(DeliveryMission.claim)
            .selectinload(Claim.consumer),
            selectinload(DeliveryMission.courier),
        )
        .where(DeliveryMission.id == mission_id)
    )
    mission = result.scalar_one_or_none()
    if not mission:
        return None

    listing = mission.claim.listing
    return {
        "id": mission.id,
        "claim_id": mission.claim_id,
        "courier_id": mission.courier_id,
        "courier_name": mission.courier.full_name if mission.courier else None,
        "status": mission.status.value,
        "courier_lat": mission.courier_lat,
        "courier_lng": mission.courier_lng,
        "vendor_lat": mission.vendor_lat,
        "vendor_lng": mission.vendor_lng,
        "vendor_name": listing.vendor.business_name,
        "vendor_address": listing.vendor.address,
        "consumer_lat": mission.consumer_lat,
        "consumer_lng": mission.consumer_lng,
        "consumer_name": mission.claim.consumer.full_name,
        "product_name": listing.product.name,
        "discount_price": listing.discount_price,
        "eta_minutes": mission.eta_minutes,
        "created_at": mission.created_at.isoformat() if mission.created_at else None,
        "accepted_at": mission.accepted_at.isoformat() if mission.accepted_at else None,
        "picked_up_at": mission.picked_up_at.isoformat() if mission.picked_up_at else None,
        "delivered_at": mission.delivered_at.isoformat() if mission.delivered_at else None,
    }
