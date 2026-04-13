"""
Verification Service — TOTP-based secure tokens and GPS proximity verification.

Replaces static QR codes with time-based rotating tokens that expire every 30 seconds,
preventing screenshot-sharing fraud.
"""

import math
import pyotp
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from fastapi import HTTPException

from app.models import Claim, ClaimStatus, Listing, Vendor


def generate_totp_secret() -> str:
    """Generate a random TOTP secret for a claim."""
    return pyotp.random_base32()


def get_current_totp(secret: str) -> str:
    """Get the current 6-digit TOTP code (valid for 30 seconds)."""
    totp = pyotp.TOTP(secret, interval=30)
    return totp.now()


def verify_totp_token(secret: str, token: str) -> bool:
    """
    Verify a TOTP token. Allows a 1-step window (±30 seconds)
    to account for slight clock differences.
    """
    totp = pyotp.TOTP(secret, interval=30)
    return totp.verify(token, valid_window=1)


def get_totp_time_remaining(interval: int = 30) -> int:
    """Get seconds remaining until current TOTP expires."""
    now = datetime.now(timezone.utc)
    elapsed = int(now.timestamp()) % interval
    return interval - elapsed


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


def check_proximity(
    user_lat: float,
    user_lng: float,
    vendor_lat: float,
    vendor_lng: float,
    max_distance_km: float = 0.1,  # 100 meters
) -> tuple[bool, float]:
    """
    Check if user is within proximity of vendor.
    Returns (is_near, distance_meters).
    """
    distance_km = haversine_distance(user_lat, user_lng, vendor_lat, vendor_lng)
    distance_m = distance_km * 1000
    return distance_m <= (max_distance_km * 1000), round(distance_m, 1)


async def verify_vendor_scan(
    db: AsyncSession,
    claim_id: int,
    totp_code: str,
) -> dict:
    """
    Vendor scans consumer's TOTP code. Validates against stored secret.
    """
    result = await db.execute(
        select(Claim)
        .options(
            selectinload(Claim.listing).selectinload(Listing.product),
            selectinload(Claim.listing).selectinload(Listing.vendor),
            selectinload(Claim.consumer),
        )
        .where(Claim.id == claim_id)
    )
    claim = result.scalar_one_or_none()

    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    if claim.status != ClaimStatus.reserved:
        raise HTTPException(status_code=409, detail=f"Claim is {claim.status.value}, not active")
    if not claim.totp_secret:
        raise HTTPException(status_code=400, detail="No TOTP secret set for this claim")

    is_valid = verify_totp_token(claim.totp_secret, totp_code)

    if not is_valid:
        return {
            "verified": False,
            "message": "Invalid or expired code. Please ask the consumer for a fresh code.",
        }

    return {
        "verified": True,
        "claim_id": claim.id,
        "consumer_name": claim.consumer.full_name,
        "product_name": claim.listing.product.name,
        "message": "✅ Code verified! Waiting for consumer GPS confirmation.",
    }


async def confirm_consumer_pickup(
    db: AsyncSession,
    claim_id: int,
    consumer_lat: float,
    consumer_lng: float,
) -> dict:
    """
    Consumer confirms pickup. GPS must show they are at the vendor's location.
    """
    result = await db.execute(
        select(Claim)
        .options(
            selectinload(Claim.listing).selectinload(Listing.vendor),
            selectinload(Claim.listing).selectinload(Listing.product),
        )
        .where(Claim.id == claim_id)
    )
    claim = result.scalar_one_or_none()

    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    if claim.status != ClaimStatus.reserved:
        raise HTTPException(status_code=409, detail="Claim is not in reserved state")

    vendor = claim.listing.vendor
    is_near, distance_m = check_proximity(
        consumer_lat, consumer_lng, vendor.lat, vendor.lng
    )

    if not is_near:
        return {
            "confirmed": False,
            "distance_m": distance_m,
            "message": f"You are {distance_m}m from the vendor. Please get closer (within 100m) to confirm pickup.",
        }

    # Mark as picked up
    claim.status = ClaimStatus.picked_up
    claim.picked_up_at = datetime.now(timezone.utc)
    claim.verified_at = datetime.now(timezone.utc)
    await db.flush()

    return {
        "confirmed": True,
        "claim_id": claim.id,
        "distance_m": distance_m,
        "product_name": claim.listing.product.name,
        "vendor_name": vendor.business_name,
        "message": "🎉 Pickup confirmed! Thank you for rescuing food!",
    }
