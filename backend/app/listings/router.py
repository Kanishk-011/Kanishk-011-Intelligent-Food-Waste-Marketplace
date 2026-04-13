"""
Listings Router — POST /list-bag and GET /browse endpoints.
"""

from typing import Annotated
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import require_vendor, get_current_user
from app.models import User, Vendor
from app.listings.schemas import ListingCreate, ListingResponse
from app.listings.service import create_listing, browse_listings

router = APIRouter(prefix="/listings", tags=["Marketplace Listings"])


@router.post("/list-bag", response_model=ListingResponse, status_code=201)
async def list_bag(
    data: ListingCreate,
    current_user: Annotated[User, Depends(require_vendor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """
    One-Tap List: Convert a predicted surplus into an active marketplace listing.
    Vendor-only endpoint.
    """
    # Get vendor profile
    result = await db.execute(
        select(Vendor).where(Vendor.user_id == current_user.id)
    )
    vendor = result.scalar_one_or_none()
    if not vendor:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Vendor profile not found")

    listing = await create_listing(db, data, vendor)

    # Re-fetch with relationships for response
    from sqlalchemy.orm import selectinload
    result = await db.execute(
        select(type(listing))
        .options(selectinload(type(listing).vendor), selectinload(type(listing).product))
        .where(type(listing).id == listing.id)
    )
    listing = result.scalar_one()

    return ListingResponse(
        id=listing.id,
        product_id=listing.product_id,
        product_name=listing.product.name,
        vendor_id=listing.vendor_id,
        vendor_name=listing.vendor.business_name,
        vendor_lat=listing.vendor.lat,
        vendor_lng=listing.vendor.lng,
        predicted_surplus=listing.predicted_surplus,
        original_price=listing.original_price,
        discount_price=listing.discount_price,
        weight_kg=listing.weight_kg,
        status=listing.status,
        description=listing.description,
        created_at=listing.created_at,
        expires_at=listing.expires_at,
    )


@router.get("/browse", response_model=list[ListingResponse])
async def browse(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    lat: float = Query(..., ge=-90, le=90, description="User latitude"),
    lng: float = Query(..., ge=-180, le=180, description="User longitude"),
    radius_km: float = Query(default=5.0, ge=0.5, le=1000.0, description="Search radius in km"),
    limit: int = Query(default=20, ge=1, le=100),
):
    """
    Browse active surplus listings within a given radius.
    Results sorted by proximity (nearest first).
    """
    return await browse_listings(db, lat, lng, radius_km, limit)
