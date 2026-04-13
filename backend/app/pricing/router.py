"""
Pricing Router — Dynamic pricing endpoints and flash deal queries.
"""

from typing import Annotated
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models import User, Listing, ListingStatus
from app.pricing.service import calculate_time_decay_price, get_urgency_badge, get_time_remaining_display

router = APIRouter(prefix="/pricing", tags=["Dynamic Pricing"])


@router.get("/flash-deals")
async def get_flash_deals(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """
    Returns listings that qualify as 'flash deals' — those with urgency badges.
    These listings have significant time elapsed and prices dropping.
    """
    from sqlalchemy.orm import selectinload

    result = await db.execute(
        select(Listing)
        .options(
            selectinload(Listing.vendor),
            selectinload(Listing.product),
        )
        .where(Listing.status == ListingStatus.active)
    )
    listings = result.scalars().all()

    flash_deals = []
    for listing in listings:
        badge = get_urgency_badge(listing)
        if badge:
            dynamic_price = calculate_time_decay_price(listing)
            time_remaining = get_time_remaining_display(listing)
            flash_deals.append({
                "id": listing.id,
                "product_name": listing.product.name,
                "vendor_name": listing.vendor.business_name,
                "original_price": listing.original_price,
                "initial_discount_price": listing.discount_price,
                "current_dynamic_price": dynamic_price,
                "urgency_badge": badge,
                "time_remaining": time_remaining,
                "savings_percent": round(
                    (1 - dynamic_price / listing.original_price) * 100, 1
                ),
            })

    # Sort by urgency (last_chance first)
    badge_order = {"last_chance": 0, "final_price": 1, "dropping_soon": 2}
    flash_deals.sort(key=lambda x: badge_order.get(x["urgency_badge"], 3))

    return flash_deals


@router.post("/recalculate")
async def trigger_recalculation(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Manually trigger price recalculation for all active listings (admin/debug)."""
    result = await db.execute(
        select(Listing).where(Listing.status == ListingStatus.active)
    )
    listings = result.scalars().all()

    updated = 0
    for listing in listings:
        listing.current_dynamic_price = calculate_time_decay_price(listing)
        updated += 1

    await db.flush()

    return {"message": f"Recalculated prices for {updated} active listings."}
