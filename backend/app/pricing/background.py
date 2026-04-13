"""
Background Pricing Task — Recalculates dynamic prices every 15 minutes.
Registered in main.py lifespan for automatic execution.
"""

import asyncio
from datetime import datetime, timezone

from sqlalchemy import select
from app.core.database import AsyncSessionLocal
from app.models import Listing, ListingStatus
from app.pricing.service import calculate_time_decay_price


async def price_decay_loop():
    """
    Background loop that recalculates `current_dynamic_price` for all active listings.
    Runs every 15 minutes. Also auto-expires listings past their expiry time.
    """
    while True:
        try:
            async with AsyncSessionLocal() as db:
                result = await db.execute(
                    select(Listing).where(Listing.status == ListingStatus.active)
                )
                active_listings = result.scalars().all()

                now = datetime.now(timezone.utc)
                updated_count = 0

                for listing in active_listings:
                    expires = listing.expires_at
                    if expires and expires.tzinfo is None:
                        expires = expires.replace(tzinfo=timezone.utc)

                    # Auto-expire if past deadline
                    if expires and now > expires:
                        listing.status = ListingStatus.expired
                        updated_count += 1
                        continue

                    # Recalculate dynamic price
                    new_price = calculate_time_decay_price(listing)
                    listing.current_dynamic_price = new_price
                    updated_count += 1

                await db.commit()
                print(f"[PRICE] Price decay: updated {updated_count} listings at {now.strftime('%H:%M:%S')}")

        except Exception as e:
            print(f"[ERROR] Price decay error: {e}")

        # Wait 15 minutes before next recalculation
        await asyncio.sleep(15 * 60)
