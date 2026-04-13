"""
Geofencing Service — Proximity detection, zone management, and heatmap generation.
"""

import math
from datetime import datetime, timezone
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Listing, Vendor, ListingStatus
from app.core.config import RAJASTHAN_CITIES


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


# ─── Predefined High Surplus Zones (Rajasthan cities) ────

HIGH_SURPLUS_ZONES = [
    {
        "id": f"zone_{key}",
        "name": f"{city['name']} Market Zone",
        "lat": city["lat"],
        "lng": city["lng"],
        "radius_km": 3.0,
        "city": city["name"],
    }
    for key, city in RAJASTHAN_CITIES.items()
]


async def get_nearby_deals(
    db: AsyncSession,
    lat: float,
    lng: float,
    radius_km: float = 0.5,
) -> list[dict]:
    """
    Find active listings within a very close radius for push notification payloads.
    Returns notification-style data with title, body, distance.
    """
    result = await db.execute(
        select(Listing)
        .options(
            selectinload(Listing.vendor),
            selectinload(Listing.product),
        )
        .where(
            Listing.status == ListingStatus.active,
            Listing.expires_at > datetime.now(timezone.utc),
        )
    )
    listings = result.scalars().all()

    nearby = []
    for listing in listings:
        distance = haversine_distance(lat, lng, listing.vendor.lat, listing.vendor.lng)
        if distance <= radius_km:
            distance_m = round(distance * 1000)
            nearby.append({
                "listing_id": listing.id,
                "title": f"🔥 Hot Deal Nearby!",
                "body": f"'{listing.vendor.business_name}' just listed {listing.product.name} — {distance_m}m away from you!",
                "vendor_name": listing.vendor.business_name,
                "product_name": listing.product.name,
                "distance_m": distance_m,
                "discount_price": listing.current_dynamic_price or listing.discount_price,
                "original_price": listing.original_price,
                "vendor_lat": listing.vendor.lat,
                "vendor_lng": listing.vendor.lng,
            })

    nearby.sort(key=lambda x: x["distance_m"])
    return nearby


def check_zone_entry(lat: float, lng: float) -> dict | None:
    """
    Check if user coordinates are inside any High Surplus Zone.
    Returns zone info if inside, None otherwise.
    """
    for zone in HIGH_SURPLUS_ZONES:
        distance = haversine_distance(lat, lng, zone["lat"], zone["lng"])
        if distance <= zone["radius_km"]:
            return {
                "zone_id": zone["id"],
                "zone_name": zone["name"],
                "city": zone["city"],
                "distance_km": round(distance, 2),
            }
    return None


async def generate_heatmap_data(db: AsyncSession) -> dict:
    """
    Generate heatmap data showing listing density across Rajasthan.
    Uses grid-based clustering of vendor locations with active listings.
    """
    result = await db.execute(
        select(Listing)
        .options(selectinload(Listing.vendor))
        .where(Listing.status == ListingStatus.active)
    )
    active_listings = result.scalars().all()

    # Cluster by vendor locations
    vendor_clusters: dict[int, dict] = {}
    for listing in active_listings:
        vid = listing.vendor_id
        if vid not in vendor_clusters:
            vendor_clusters[vid] = {
                "vendor_id": vid,
                "vendor_name": listing.vendor.business_name,
                "lat": listing.vendor.lat,
                "lng": listing.vendor.lng,
                "listing_count": 0,
                "total_surplus_kg": 0.0,
            }
        vendor_clusters[vid]["listing_count"] += 1
        vendor_clusters[vid]["total_surplus_kg"] += listing.weight_kg

    # Also include all vendors (even without active listings) for heat map
    all_vendors_result = await db.execute(select(Vendor))
    all_vendors = all_vendors_result.scalars().all()

    all_vendor_points = []
    for v in all_vendors:
        cluster = vendor_clusters.get(v.id)
        all_vendor_points.append({
            "vendor_id": v.id,
            "vendor_name": v.business_name,
            "lat": v.lat,
            "lng": v.lng,
            "listing_count": cluster["listing_count"] if cluster else 0,
            "total_surplus_kg": round(cluster["total_surplus_kg"], 2) if cluster else 0,
            "intensity": min(1.0, (cluster["listing_count"] / 5.0)) if cluster else 0.1,
        })

    # City-level summary
    city_summaries = []
    for key, city in RAJASTHAN_CITIES.items():
        city_listings = 0
        city_kg = 0.0
        for point in all_vendor_points:
            dist = haversine_distance(city["lat"], city["lng"], point["lat"], point["lng"])
            if dist <= 10:  # 10km radius for city grouping
                city_listings += point["listing_count"]
                city_kg += point["total_surplus_kg"]

        city_summaries.append({
            "city": city["name"],
            "lat": city["lat"],
            "lng": city["lng"],
            "active_listings": city_listings,
            "total_surplus_kg": round(city_kg, 2),
            "intensity": min(1.0, city_listings / 10.0) if city_listings > 0 else 0.05,
        })

    return {
        "vendor_points": all_vendor_points,
        "city_summaries": city_summaries,
        "zones": HIGH_SURPLUS_ZONES,
        "total_active_listings": len(active_listings),
        "total_vendors": len(all_vendors),
    }
