"""
Impact & Vendor Dashboard Routers — sustainability metrics and vendor overview.
"""

import random
from datetime import datetime, timedelta, date
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from pydantic import BaseModel, Field

from app.core.database import get_db
from app.core.security import get_current_user, require_vendor
from app.models import User, Vendor, Product, SalesHistory, Listing, Claim, ListingStatus, ClaimStatus
from ml.sustainability import calculate_impact_summary, ImpactSummary

# ─── Impact Router ───────────────────────────────────────

impact_router = APIRouter(prefix="/impact", tags=["Sustainability"])


class GlobalImpact(BaseModel):
    total_food_rescued_kg: float
    total_co2_saved_kg: float
    total_water_saved_liters: float
    total_meals_equivalent: float
    total_listings_rescued: int
    trees_equivalent: float
    active_vendors: int
    active_listings: int


@impact_router.get("", response_model=GlobalImpact)
async def get_impact(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Get global sustainability impact metrics across all vendors."""
    # Get all claimed/picked-up listings
    result = await db.execute(
        select(Listing).where(
            Listing.status.in_([ListingStatus.claimed])
        )
    )
    claimed_listings = result.scalars().all()

    listings_data = [{"weight_kg": l.weight_kg} for l in claimed_listings]
    summary = calculate_impact_summary(listings_data)

    # Count active vendors and listings
    vendor_count = await db.execute(select(func.count(Vendor.id)))
    active_vendors = vendor_count.scalar() or 0

    active_count = await db.execute(
        select(func.count(Listing.id)).where(Listing.status == ListingStatus.active)
    )
    active_listings = active_count.scalar() or 0

    return GlobalImpact(
        total_food_rescued_kg=summary.total_food_rescued_kg,
        total_co2_saved_kg=summary.total_co2_saved_kg,
        total_water_saved_liters=summary.total_water_saved_liters,
        total_meals_equivalent=summary.total_meals_equivalent,
        total_listings_rescued=summary.total_listings_rescued,
        trees_equivalent=summary.trees_equivalent,
        active_vendors=active_vendors,
        active_listings=active_listings,
    )


# ─── Vendor Dashboard Router ────────────────────────────

vendor_router = APIRouter(prefix="/vendor", tags=["Vendor Dashboard"])


class ProductSummary(BaseModel):
    id: int
    name: str
    category: str
    unit_price: float
    avg_daily_stock: int
    shelf_life_days: int

    model_config = {"from_attributes": True}


class VendorListingSummary(BaseModel):
    id: int
    product_name: str
    predicted_surplus: float
    discount_price: float
    status: str
    created_at: str
    expires_at: str


class VendorDashboardResponse(BaseModel):
    vendor_name: str
    business_type: str
    products: list[ProductSummary]
    active_listings: list[VendorListingSummary]
    total_listings: int
    total_claimed: int
    total_food_rescued_kg: float
    total_co2_saved_kg: float


@vendor_router.get("/dashboard", response_model=VendorDashboardResponse)
async def get_vendor_dashboard(
    current_user: Annotated[User, Depends(require_vendor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Get vendor dashboard with products, listings, and impact metrics."""
    # Get vendor with products
    result = await db.execute(
        select(Vendor)
        .options(selectinload(Vendor.products))
        .where(Vendor.user_id == current_user.id)
    )
    vendor = result.scalar_one_or_none()
    if not vendor:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Vendor profile not found")

    # Get all listings for this vendor
    listings_result = await db.execute(
        select(Listing)
        .options(selectinload(Listing.product))
        .where(Listing.vendor_id == vendor.id)
        .order_by(Listing.created_at.desc())
    )
    all_listings = listings_result.scalars().all()

    # Categorize listings
    active_listings = [
        VendorListingSummary(
            id=l.id,
            product_name=l.product.name,
            predicted_surplus=l.predicted_surplus,
            discount_price=l.discount_price,
            status=l.status.value,
            created_at=l.created_at.isoformat(),
            expires_at=l.expires_at.isoformat(),
        )
        for l in all_listings if l.status == ListingStatus.active
    ]

    claimed_listings = [l for l in all_listings if l.status == ListingStatus.claimed]
    total_rescued_kg = sum(l.weight_kg for l in claimed_listings)

    return VendorDashboardResponse(
        vendor_name=vendor.business_name,
        business_type=vendor.business_type,
        products=[ProductSummary.model_validate(p) for p in vendor.products if p.is_active],
        active_listings=active_listings,
        total_listings=len(all_listings),
        total_claimed=len(claimed_listings),
        total_food_rescued_kg=round(total_rescued_kg, 2),
        total_co2_saved_kg=round(total_rescued_kg * 2.5, 2),
    )


# ─── Vendor Setup (Business Profile) ────────────────────

class VendorSetupRequest(BaseModel):
    business_name: str = Field(..., min_length=2, max_length=255)
    business_type: str = Field(default="restaurant")  # bakery, restaurant, grocery
    address: str = Field(default="Local Area")
    lat: float = Field(default=28.6139)
    lng: float = Field(default=77.2090)
    phone: str | None = None


class VendorSetupResponse(BaseModel):
    id: int
    business_name: str
    business_type: str
    message: str


@vendor_router.post("/setup", response_model=VendorSetupResponse, status_code=201)
async def setup_vendor_profile(
    data: VendorSetupRequest,
    current_user: Annotated[User, Depends(require_vendor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Create a vendor business profile for a newly registered vendor-role user."""
    # Check if vendor profile already exists
    existing = await db.execute(select(Vendor).where(Vendor.user_id == current_user.id))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Vendor profile already exists.")

    vendor = Vendor(
        user_id=current_user.id,
        business_name=data.business_name,
        business_type=data.business_type,
        address=data.address,
        lat=data.lat,
        lng=data.lng,
        phone=data.phone,
    )
    db.add(vendor)
    await db.flush()

    return VendorSetupResponse(
        id=vendor.id,
        business_name=vendor.business_name,
        business_type=vendor.business_type,
        message="Business profile created! You can now add products.",
    )


# ─── Add Product (with Cold-Start ML Backfill) ──────────

class ProductCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    category: str = Field(default="general")
    unit_price: float = Field(..., gt=0)
    avg_daily_stock: int = Field(default=50, ge=1)
    shelf_life_days: int = Field(default=3, ge=1)


class ProductCreateResponse(BaseModel):
    id: int
    name: str
    unit_price: float
    avg_daily_stock: int
    history_days_generated: int
    message: str


@vendor_router.post("/products", response_model=ProductCreateResponse, status_code=201)
async def add_product(
    data: ProductCreateRequest,
    current_user: Annotated[User, Depends(require_vendor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """
    Add a new product to the vendor's catalog.
    Automatically generates 14 days of synthetic sales history
    so the ML model can immediately predict surplus (cold-start resolver).
    """
    # Get vendor
    result = await db.execute(select(Vendor).where(Vendor.user_id == current_user.id))
    vendor = result.scalar_one_or_none()
    if not vendor:
        raise HTTPException(status_code=404, detail="Please set up your business profile first via POST /vendor/setup")

    # Create the product
    product = Product(
        vendor_id=vendor.id,
        name=data.name,
        category=data.category,
        unit_price=data.unit_price,
        avg_daily_stock=data.avg_daily_stock,
        shelf_life_days=data.shelf_life_days,
        is_active=True,
    )
    db.add(product)
    await db.flush()  # Get the product.id

    # ─── Cold-Start ML Backfill ──────────────────────────
    # Generate 14 days of realistic synthetic sales history
    # so the XGBoost model has enough data to make predictions immediately.
    days_to_generate = 14
    today = date.today()
    history_records = []

    for i in range(days_to_generate, 0, -1):
        hist_date = today - timedelta(days=i)
        stock = data.avg_daily_stock + random.randint(-5, 5)
        # Simulate realistic sales: 70-95% of stock sold
        sell_ratio = random.uniform(0.70, 0.95)
        sold = int(stock * sell_ratio)
        surplus = stock - sold

        record = SalesHistory(
            product_id=product.id,
            date=hist_date,
            units_stocked=stock,
            units_sold=sold,
            surplus_units=surplus,
            day_of_week=hist_date.weekday(),
            month=hist_date.month,
            weather_temp=round(random.uniform(20.0, 38.0), 1),
            is_holiday=random.random() < 0.05,  # 5% chance
            local_event_proximity=round(random.uniform(0.0, 0.3), 2),
        )
        history_records.append(record)

    db.add_all(history_records)
    await db.commit()

    return ProductCreateResponse(
        id=product.id,
        name=product.name,
        unit_price=product.unit_price,
        avg_daily_stock=product.avg_daily_stock,
        history_days_generated=days_to_generate,
        message=f"Product '{product.name}' created with {days_to_generate} days of primed sales history. Ready for AI predictions!",
    )
