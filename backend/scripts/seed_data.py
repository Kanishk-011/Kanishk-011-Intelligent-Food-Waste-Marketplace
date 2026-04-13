"""
Seed Data Generator — Creates realistic synthetic data for training the ML model.

Generates:
    - 3 vendors (bakery, restaurant, grocery store)
    - 10-12 products per vendor
    - 365 days of sales history with realistic patterns:
        * Weekday/weekend variance
        * Seasonal trends
        * Holiday spikes
        * Weather correlation
        * Local event impact
"""

import asyncio
import random
import math
from datetime import date, timedelta, datetime, timezone

from app.core.database import AsyncSessionLocal, init_db
from app.core.security import hash_password
from app.models import User, Vendor, Product, SalesHistory, UserRole

DEMO_PASSWORD_HASH = hash_password("password123")


# ─── Vendor Definitions ──────────────────────────────────

VENDORS = [
    {
        "user": {
            "email": "baker@demo.com",
            "password_hash": DEMO_PASSWORD_HASH,
            "full_name": "Maria Chen",
            "role": UserRole.vendor,
            "lat": 28.6139,
            "lng": 77.2090,
        },
        "vendor": {
            "business_name": "Golden Crust Bakery",
            "business_type": "bakery",
            "address": "42 Baker Street, Connaught Place, New Delhi",
            "lat": 28.6139,
            "lng": 77.2090,
            "phone": "+91-9876543210",
        },
        "products": [
            {"name": "Sourdough Loaf", "category": "bread", "unit_price": 180, "shelf_life_days": 3, "avg_daily_stock": 40},
            {"name": "Croissants (6-pack)", "category": "pastry", "unit_price": 250, "shelf_life_days": 2, "avg_daily_stock": 35},
            {"name": "Chocolate Muffins (4-pack)", "category": "pastry", "unit_price": 200, "shelf_life_days": 3, "avg_daily_stock": 30},
            {"name": "Baguette", "category": "bread", "unit_price": 120, "shelf_life_days": 1, "avg_daily_stock": 50},
            {"name": "Cinnamon Rolls (3-pack)", "category": "pastry", "unit_price": 280, "shelf_life_days": 2, "avg_daily_stock": 25},
            {"name": "Whole Wheat Bread", "category": "bread", "unit_price": 150, "shelf_life_days": 4, "avg_daily_stock": 45},
            {"name": "Blueberry Scones (4-pack)", "category": "pastry", "unit_price": 220, "shelf_life_days": 2, "avg_daily_stock": 20},
            {"name": "Garlic Focaccia", "category": "bread", "unit_price": 160, "shelf_life_days": 2, "avg_daily_stock": 30},
            {"name": "Danish Pastry Assorted", "category": "pastry", "unit_price": 300, "shelf_life_days": 1, "avg_daily_stock": 25},
            {"name": "Banana Bread Slice", "category": "cake", "unit_price": 100, "shelf_life_days": 3, "avg_daily_stock": 35},
        ],
    },
    {
        "user": {
            "email": "chef@demo.com",
            "password_hash": DEMO_PASSWORD_HASH,
            "full_name": "Rajesh Kumar",
            "role": UserRole.vendor,
            "lat": 28.6329,
            "lng": 77.2195,
        },
        "vendor": {
            "business_name": "Spice Route Kitchen",
            "business_type": "restaurant",
            "address": "15 Chandni Chowk Road, Old Delhi",
            "lat": 28.6329,
            "lng": 77.2195,
            "phone": "+91-9876543211",
        },
        "products": [
            {"name": "Butter Chicken Meal", "category": "prepared_meal", "unit_price": 350, "shelf_life_days": 1, "avg_daily_stock": 60},
            {"name": "Paneer Tikka Wrap", "category": "prepared_meal", "unit_price": 220, "shelf_life_days": 1, "avg_daily_stock": 40},
            {"name": "Dal Makhani Bowl", "category": "prepared_meal", "unit_price": 200, "shelf_life_days": 1, "avg_daily_stock": 45},
            {"name": "Biryani Family Pack", "category": "prepared_meal", "unit_price": 500, "shelf_life_days": 1, "avg_daily_stock": 30},
            {"name": "Samosa (6-pack)", "category": "snack", "unit_price": 150, "shelf_life_days": 1, "avg_daily_stock": 55},
            {"name": "Mixed Veg Curry", "category": "prepared_meal", "unit_price": 180, "shelf_life_days": 1, "avg_daily_stock": 35},
            {"name": "Tandoori Roti (10-pack)", "category": "bread", "unit_price": 100, "shelf_life_days": 1, "avg_daily_stock": 70},
            {"name": "Gulab Jamun (6-pack)", "category": "dessert", "unit_price": 180, "shelf_life_days": 2, "avg_daily_stock": 30},
            {"name": "Mango Lassi (500ml)", "category": "beverage", "unit_price": 120, "shelf_life_days": 1, "avg_daily_stock": 40},
            {"name": "Aloo Paratha (3-pack)", "category": "bread", "unit_price": 160, "shelf_life_days": 1, "avg_daily_stock": 50},
            {"name": "Raita Bowl", "category": "side", "unit_price": 80, "shelf_life_days": 1, "avg_daily_stock": 35},
        ],
    },
    {
        "user": {
            "email": "grocer@demo.com",
            "password_hash": DEMO_PASSWORD_HASH,
            "full_name": "Priya Sharma",
            "role": UserRole.vendor,
            "lat": 28.5921,
            "lng": 77.2307,
        },
        "vendor": {
            "business_name": "FreshMart Express",
            "business_type": "grocery",
            "address": "88 Lodhi Road, South Delhi",
            "lat": 28.5921,
            "lng": 77.2307,
            "phone": "+91-9876543212",
        },
        "products": [
            {"name": "Mixed Salad Pack", "category": "produce", "unit_price": 120, "shelf_life_days": 3, "avg_daily_stock": 50},
            {"name": "Fresh Fruit Bowl", "category": "produce", "unit_price": 200, "shelf_life_days": 3, "avg_daily_stock": 40},
            {"name": "Yogurt Variety Pack", "category": "dairy", "unit_price": 180, "shelf_life_days": 5, "avg_daily_stock": 45},
            {"name": "Sandwich Platter", "category": "prepared", "unit_price": 250, "shelf_life_days": 1, "avg_daily_stock": 30},
            {"name": "Fresh Juice (1L)", "category": "beverage", "unit_price": 150, "shelf_life_days": 2, "avg_daily_stock": 35},
            {"name": "Organic Milk (1L)", "category": "dairy", "unit_price": 90, "shelf_life_days": 4, "avg_daily_stock": 60},
            {"name": "Seasonal Vegetables Pack", "category": "produce", "unit_price": 160, "shelf_life_days": 4, "avg_daily_stock": 55},
            {"name": "Cheese Selection", "category": "dairy", "unit_price": 350, "shelf_life_days": 7, "avg_daily_stock": 25},
            {"name": "Ready-to-Eat Pasta", "category": "prepared", "unit_price": 220, "shelf_life_days": 2, "avg_daily_stock": 30},
            {"name": "Smoothie Pack (3-pack)", "category": "beverage", "unit_price": 280, "shelf_life_days": 2, "avg_daily_stock": 25},
            {"name": "Egg Carton (12)", "category": "dairy", "unit_price": 110, "shelf_life_days": 10, "avg_daily_stock": 50},
            {"name": "Hummus & Dip Trio", "category": "prepared", "unit_price": 190, "shelf_life_days": 5, "avg_daily_stock": 20},
        ],
    },
]

# Consumer demo accounts
CONSUMERS = [
    {
        "email": "consumer1@demo.com",
        "password_hash": DEMO_PASSWORD_HASH,
        "full_name": "Aarav Patel",
        "role": UserRole.consumer,
        "lat": 28.6100,
        "lng": 77.2150,
    },
    {
        "email": "consumer2@demo.com",
        "password_hash": "$2b$12$LJ3m4ys3Lp0E8S5iUq2Sku8Qa3RCeCnKV4sFnHqg8WlHqkQx7gOHW",
        "full_name": "Sneha Gupta",
        "role": UserRole.consumer,
        "lat": 28.6200,
        "lng": 77.2250,
    },
]

# Indian national holidays (month, day)
HOLIDAYS = [
    (1, 1), (1, 26), (3, 14), (3, 29), (4, 14), (4, 21),
    (5, 1), (5, 23), (6, 17), (7, 17), (8, 15), (8, 26),
    (9, 5), (10, 2), (10, 12), (10, 24), (11, 1), (11, 14),
    (12, 25), (12, 31),
]


def _is_holiday(d: date) -> bool:
    return (d.month, d.day) in HOLIDAYS


def _get_weather_temp(d: date) -> float:
    """Simulate Delhi-like weather: hot summers, cool winters."""
    day_of_year = d.timetuple().tm_yday
    # Sinusoidal temperature curve: peaks in June (~42°C), troughs in Jan (~8°C)
    base_temp = 25 + 17 * math.sin((day_of_year - 80) * 2 * math.pi / 365)
    return round(base_temp + random.gauss(0, 3), 1)


def _get_event_proximity(d: date) -> float:
    """Simulate local events — higher on weekends and special dates."""
    if d.weekday() >= 5:  # Weekend
        return round(min(1.0, random.gauss(0.5, 0.2)), 2)
    if _is_holiday(d):
        return round(min(1.0, random.gauss(0.7, 0.15)), 2)
    return round(max(0.0, random.gauss(0.15, 0.1)), 2)


def _generate_daily_sales(product: dict, d: date, weather_temp: float,
                          is_holiday: bool, event_proximity: float) -> dict:
    """
    Generate realistic daily sales for a product with multiple variance factors.
    """
    avg_stock = product["avg_daily_stock"]

    # Base demand = avg stock * sell-through rate (~75-90%)
    base_sell_through = random.uniform(0.75, 0.90)

    # Day-of-week factor: weekends see +15-25% for food businesses
    dow = d.weekday()
    if dow >= 5:
        dow_factor = random.uniform(1.10, 1.25)
    elif dow == 4:  # Friday boost
        dow_factor = random.uniform(1.05, 1.15)
    else:
        dow_factor = random.uniform(0.85, 1.05)

    # Seasonal temperature impact
    if product["category"] in ("beverage", "produce", "dairy"):
        # Hot weather = more beverage/produce demand
        temp_factor = 1.0 + (weather_temp - 25) * 0.008
    elif product["category"] in ("bread", "pastry", "prepared_meal"):
        # Moderate temp preference
        temp_factor = 1.0 - abs(weather_temp - 22) * 0.004
    else:
        temp_factor = 1.0
    temp_factor = max(0.7, min(1.3, temp_factor))

    # Holiday effect: increased stocking but demand can be unpredictable
    holiday_factor = random.uniform(1.1, 1.35) if is_holiday else 1.0

    # Event proximity effect
    event_factor = 1.0 + event_proximity * random.uniform(0.1, 0.3)

    # Calculate units stocked (vendor slightly overestimates to avoid stockouts)
    stock_variability = random.uniform(0.9, 1.15)
    units_stocked = max(5, int(avg_stock * stock_variability * holiday_factor))

    # Calculate units sold
    demand = base_sell_through * dow_factor * temp_factor * holiday_factor * event_factor
    units_sold = max(1, min(units_stocked, int(avg_stock * demand + random.gauss(0, 3))))

    surplus = units_stocked - units_sold

    return {
        "date": d,
        "units_stocked": units_stocked,
        "units_sold": units_sold,
        "surplus_units": max(0, surplus),
        "day_of_week": dow,
        "month": d.month,
        "weather_temp": weather_temp,
        "is_holiday": is_holiday,
        "local_event_proximity": event_proximity,
    }


async def seed():
    """Main seeding function — populates the database with synthetic data."""
    await init_db()

    async with AsyncSessionLocal() as session:
        print("🌱 Seeding database...")

        # Create consumer accounts
        for consumer_data in CONSUMERS:
            user = User(**consumer_data)
            session.add(user)
        print(f"  ✅ Created {len(CONSUMERS)} consumer accounts")

        # Create vendors with products and sales history
        total_records = 0
        start_date = date(2025, 3, 28)  # 1 year of data
        end_date = date(2026, 3, 27)

        for vendor_data in VENDORS:
            # Create user
            user = User(**vendor_data["user"])
            session.add(user)
            await session.flush()  # Get user.id

            # Create vendor
            vendor = Vendor(user_id=user.id, **vendor_data["vendor"])
            session.add(vendor)
            await session.flush()  # Get vendor.id

            print(f"  🏪 {vendor.business_name} ({len(vendor_data['products'])} products)")

            # Create products and sales history
            for prod_data in vendor_data["products"]:
                product = Product(vendor_id=vendor.id, **prod_data)
                session.add(product)
                await session.flush()  # Get product.id

                # Generate 365 days of sales history
                current = start_date
                while current <= end_date:
                    weather = _get_weather_temp(current)
                    holiday = _is_holiday(current)
                    event = _get_event_proximity(current)

                    sales = _generate_daily_sales(prod_data, current, weather, holiday, event)
                    record = SalesHistory(product_id=product.id, **sales)
                    session.add(record)
                    total_records += 1
                    current += timedelta(days=1)

        await session.commit()
        print(f"\n  📊 Generated {total_records:,} sales history records")
        print("  ✅ Seeding complete!")


if __name__ == "__main__":
    asyncio.run(seed())
