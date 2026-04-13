"""
Claims Router — PATCH /claim/{listing_id} endpoint.
"""

from typing import Annotated
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import require_consumer
from app.models import User
from app.claims.schemas import ClaimResponse
from app.claims.service import claim_listing

router = APIRouter(prefix="/claims", tags=["Claims & Pickup"])


@router.patch("/claim/{listing_id}", response_model=ClaimResponse)
async def claim(
    listing_id: int,
    current_user: Annotated[User, Depends(require_consumer)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """
    Claim a surplus listing for pickup.
    Generates a QR code for showing at the vendor for verification.
    Consumer-only endpoint.
    """
    claim_obj, listing = await claim_listing(db, listing_id, current_user.id)

    return ClaimResponse(
        id=claim_obj.id,
        listing_id=listing.id,
        consumer_id=current_user.id,
        product_name=listing.product.name,
        vendor_name=listing.vendor.business_name,
        vendor_address=listing.vendor.address,
        discount_price=listing.discount_price,
        weight_kg=listing.weight_kg,
        qr_code=claim_obj.qr_code,
        status=claim_obj.status,
        claimed_at=claim_obj.claimed_at,
        pickup_deadline=listing.expires_at,
    )
