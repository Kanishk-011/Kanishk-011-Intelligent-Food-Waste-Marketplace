"""
Dynamic Pricing Service — Time-decay "Race the Clock" pricing logic.

As the listing approaches its expiry_at time, the price decays
from the initial discount_price down to a floor (30% of original).
"""

from datetime import datetime, timezone
from app.models import Listing


def calculate_time_decay_price(listing: Listing) -> float:
    """
    Calculate current dynamic price based on time remaining until expiry.

    Formula:
        remaining_fraction = time_remaining / total_window
        dynamic_price = floor_price + (discount_price - floor_price) * remaining_fraction

    Example: A bag listed at 6:00 PM (expires at 9:00 PM) starts at ₹150.
    At 8:30 PM, remaining_fraction = 0.167, dynamic_price ≈ ₹82.
    """
    now = datetime.now(timezone.utc)

    created = listing.created_at
    expires = listing.expires_at

    # Ensure timezone-aware comparisons
    if created and created.tzinfo is None:
        created = created.replace(tzinfo=timezone.utc)
    if expires and expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)

    total_window = (expires - created).total_seconds()
    if total_window <= 0:
        return listing.discount_price

    time_remaining = max(0, (expires - now).total_seconds())
    remaining_fraction = time_remaining / total_window

    # Floor: never below 30% of original price
    floor_price = listing.original_price * 0.30
    base_price = listing.discount_price

    # Decay from base_price toward floor_price as time runs out
    dynamic_price = floor_price + (base_price - floor_price) * remaining_fraction

    # Clamp: never below floor, never above base discount price
    dynamic_price = max(floor_price, min(base_price, dynamic_price))

    return round(dynamic_price, 2)


def get_urgency_badge(listing: Listing) -> str | None:
    """
    Determine urgency badge based on how much time has elapsed.

    Returns:
        None — More than 60% time remaining (no badge)
        "dropping_soon" — 40-60% time remaining
        "final_price" — 15-40% time remaining
        "last_chance" — Less than 15% remaining
    """
    now = datetime.now(timezone.utc)

    created = listing.created_at
    expires = listing.expires_at

    if created and created.tzinfo is None:
        created = created.replace(tzinfo=timezone.utc)
    if expires and expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)

    total_window = (expires - created).total_seconds()
    if total_window <= 0:
        return "last_chance"

    elapsed = (now - created).total_seconds()
    elapsed_fraction = elapsed / total_window

    if elapsed_fraction >= 0.85:
        return "last_chance"
    elif elapsed_fraction >= 0.60:
        return "final_price"
    elif elapsed_fraction >= 0.40:
        return "dropping_soon"
    return None


def get_time_remaining_display(listing: Listing) -> dict:
    """Get human-readable time remaining for countdown display."""
    now = datetime.now(timezone.utc)
    expires = listing.expires_at
    if expires and expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)

    remaining_seconds = max(0, (expires - now).total_seconds())
    hours = int(remaining_seconds // 3600)
    minutes = int((remaining_seconds % 3600) // 60)
    seconds = int(remaining_seconds % 60)

    return {
        "hours": hours,
        "minutes": minutes,
        "seconds": seconds,
        "total_seconds": int(remaining_seconds),
        "display": f"{hours}h {minutes}m" if hours > 0 else f"{minutes}m {seconds}s",
    }
