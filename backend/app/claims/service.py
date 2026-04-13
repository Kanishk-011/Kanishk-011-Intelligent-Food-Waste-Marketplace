"""
Claims Service — TOTP-secured QR code generation and reservation logic.

Generates rotating TOTP tokens instead of static QR codes to prevent
screenshot-sharing fraud.
"""

import json
import base64
import io
from datetime import datetime, timezone

import qrcode
import pyotp
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from fastapi import HTTPException, status

from app.models import Listing, Claim, ListingStatus, ClaimStatus
from app.verification.service import generate_totp_secret


def generate_qr_code(data: dict) -> str:
    """
    Generate a QR code from a data dict and return as base64-encoded PNG string.
    """
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=4,
    )
    qr.add_data(json.dumps(data))
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)
    return base64.b64encode(buffer.read()).decode("utf-8")


async def claim_listing(
    db: AsyncSession,
    listing_id: int,
    consumer_id: int,
) -> tuple:
    """
    Reserve a listing for pickup. Generates a TOTP-secured QR code.

    The QR code encodes the claim ID and a hint, while the actual
    verification uses rotating TOTP codes that expire every 30 seconds.

    Raises:
        HTTPException 404: Listing not found
        HTTPException 409: Listing already claimed or expired
    """
    # Fetch listing with relationships
    result = await db.execute(
        select(Listing)
        .options(
            selectinload(Listing.vendor),
            selectinload(Listing.product),
            selectinload(Listing.claim),
        )
        .where(Listing.id == listing_id)
    )
    listing = result.scalar_one_or_none()

    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")

    if listing.status != ListingStatus.active:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Listing is {listing.status.value}, not available for claiming",
        )

    if listing.expires_at and listing.expires_at.replace(tzinfo=None) < datetime.utcnow():
        # Auto-expire
        listing.status = ListingStatus.expired
        await db.flush()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Listing has expired",
        )

    if listing.claim:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Listing already claimed",
        )

    # Generate TOTP secret for secure rotating codes
    totp_secret = generate_totp_secret()

    # Generate QR code with claim reference (not the TOTP secret itself)
    now = datetime.utcnow()
    qr_data = {
        "claim_type": "food_waste_marketplace",
        "listing_id": listing.id,
        "consumer_id": consumer_id,
        "vendor": listing.vendor.business_name,
        "product": listing.product.name,
        "price": listing.current_dynamic_price or listing.discount_price,
        "claimed_at": now.isoformat(),
        "pickup_by": listing.expires_at.isoformat(),
        "security": "totp_protected",
        "instructions": "Use the 6-digit rotating code from the app for verification",
    }
    qr_code_b64 = generate_qr_code(qr_data)

    # Create claim with TOTP secret
    claim = Claim(
        listing_id=listing.id,
        consumer_id=consumer_id,
        qr_code=qr_code_b64,
        totp_secret=totp_secret,
        status=ClaimStatus.reserved,
    )
    db.add(claim)

    # Update listing status
    listing.status = ListingStatus.claimed
    await db.flush()

    return claim, listing
