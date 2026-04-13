"""
Listings Service — Business logic for creating and browsing marketplace listings.

Includes Haversine distance calculation for geolocation-based filtering
and dynamic pricing integration.
"""

import math
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from fastapi import HTTPException

from app.models import Listing, Product, Vendor, ListingStatus
from app.listings.schemas import ListingCreate, ListingResponse
from app.pricing.service import calculate_time_decay_price, get_urgency_badge, get_time_remaining_display


def haversine_distance(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """
    Calculate the great-circle distance between two points on Earth (in km).
    Uses the Haversine formula.
    """
    R = 6371.0  # Earth's radius in km

    lat1_r, lat2_r = math.radians(lat1), math.radians(lat2)
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1_r) * math.cos(lat2_r) * math.sin(dlng / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c


async def create_listing(
    db: AsyncSession,
    data: ListingCreate,
    vendor: Vendor,
) -> Listing:
    """
    Create a new marketplace listing from a surplus prediction.
    This is the "One-Tap List" action.
    """
    # Verify product belongs to vendor
    result = await db.execute(
        select(Product).where(
            Product.id == data.product_id,
            Product.vendor_id == vendor.id,
        )
    )
    product = result.scalar_one_or_none()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found or not yours")

    # Calculate discount price
    discount_price = round(product.unit_price * (1 - data.discount_percent / 100), 2)

    listing = Listing(
        product_id=product.id,
        vendor_id=vendor.id,
        predicted_surplus=data.predicted_surplus,
        original_price=product.unit_price,
        discount_price=discount_price,
        current_dynamic_price=discount_price,  # Start at full discount price
        weight_kg=data.weight_kg,
        description=data.description or f"Surplus {product.name} — save food, save money!",
        status=ListingStatus.active,
        expires_at=datetime.utcnow() + timedelta(hours=data.expires_in_hours),
    )

    db.add(listing)
    await db.flush()
    return listing


async def browse_listings(
    db: AsyncSession,
    lat: float,
    lng: float,
    radius_km: float = 5.0,
    limit: int = 20,
) -> list[dict]:
    """
    Fetch active listings within a given radius, sorted by distance.
    Uses Haversine formula for distance calculation.
    Includes dynamic pricing and urgency badges.
    """
    # Get all active listings with vendor/product info
    result = await db.execute(
        select(Listing)
        .options(
            selectinload(Listing.vendor),
            selectinload(Listing.product),
        )
        .where(
            Listing.status == ListingStatus.active,
            Listing.expires_at > datetime.utcnow(),
        )
    )
    listings = result.scalars().all()

    # Calculate distance and filter by radius
    listings_with_distance = []
    for listing in listings:
        distance = haversine_distance(lat, lng, listing.vendor.lat, listing.vendor.lng)
        if distance <= radius_km:
            listings_with_distance.append({
                "listing": listing,
                "distance_km": round(distance, 2),
            })

    # Sort by distance (nearest first)
    listings_with_distance.sort(key=lambda x: x["distance_km"])

    # Apply limit
    listings_with_distance = listings_with_distance[:limit]

    # Build response dicts with dynamic pricing
    results = []
    for item in listings_with_distance:
        listing = item["listing"]
        dynamic_price = calculate_time_decay_price(listing)
        badge = get_urgency_badge(listing)
        time_remaining = get_time_remaining_display(listing)

        results.append(
            ListingResponse(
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
                current_dynamic_price=dynamic_price,
                urgency_badge=badge,
                time_remaining=time_remaining,
                weight_kg=listing.weight_kg,
                status=listing.status,
                description=listing.description,
                created_at=listing.created_at,
                expires_at=listing.expires_at,
                distance_km=item["distance_km"],
            )
        )

    return results
