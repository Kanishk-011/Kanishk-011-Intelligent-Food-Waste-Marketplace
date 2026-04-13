"""
SQLAlchemy ORM Models — All core tables for the Food Waste Marketplace.

Tables:
    - users: Authentication and geolocation
    - vendors: Business profiles linked to users
    - products: Product catalog per vendor
    - sales_history: Historical sales data for ML training
    - listings: Active marketplace surplus listings
    - claims: Consumer reservations with QR codes
    - delivery_missions: Courier delivery tracking
    - payments: Payment records with split payouts
"""

import enum
from datetime import datetime, timezone
from sqlalchemy import (
    String, Integer, Float, Boolean, DateTime, Date,
    ForeignKey, Text, Enum as SAEnum,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base


# ─── Enums ───────────────────────────────────────────────

class UserRole(str, enum.Enum):
    vendor = "vendor"
    consumer = "consumer"
    delivery_partner = "delivery_partner"


class ListingStatus(str, enum.Enum):
    active = "active"
    claimed = "claimed"
    expired = "expired"
    cancelled = "cancelled"


class ClaimStatus(str, enum.Enum):
    reserved = "reserved"
    picked_up = "picked_up"
    cancelled = "cancelled"


class MissionStatus(str, enum.Enum):
    pending = "pending"
    accepted = "accepted"
    picked_up = "picked_up"
    in_transit = "in_transit"
    delivered = "delivered"
    cancelled = "cancelled"


class PaymentStatus(str, enum.Enum):
    created = "created"
    captured = "captured"
    refunded = "refunded"
    failed = "failed"


# ─── Users ───────────────────────────────────────────────

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(SAEnum(UserRole), nullable=False)
    lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    lng: Mapped[float | None] = mapped_column(Float, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
    )

    # Relationships
    vendor: Mapped["Vendor | None"] = relationship(back_populates="user", uselist=False)
    claims: Mapped[list["Claim"]] = relationship(back_populates="consumer")
    delivery_missions: Mapped[list["DeliveryMission"]] = relationship(back_populates="courier")


# ─── Vendors ─────────────────────────────────────────────

class Vendor(Base):
    __tablename__ = "vendors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    business_name: Mapped[str] = mapped_column(String(255), nullable=False)
    business_type: Mapped[str] = mapped_column(String(100), nullable=False)  # bakery, restaurant, grocery
    address: Mapped[str] = mapped_column(String(500), nullable=False)
    lat: Mapped[float] = mapped_column(Float, nullable=False)
    lng: Mapped[float] = mapped_column(Float, nullable=False)
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    closing_time: Mapped[str | None] = mapped_column(String(10), nullable=True)  # "21:00" format

    # Relationships
    user: Mapped["User"] = relationship(back_populates="vendor")
    products: Mapped[list["Product"]] = relationship(back_populates="vendor", cascade="all, delete-orphan")
    listings: Mapped[list["Listing"]] = relationship(back_populates="vendor", cascade="all, delete-orphan")


# ─── Products ────────────────────────────────────────────

class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    vendor_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("vendors.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    unit_price: Mapped[float] = mapped_column(Float, nullable=False)
    shelf_life_days: Mapped[int] = mapped_column(Integer, nullable=False)
    avg_daily_stock: Mapped[int] = mapped_column(Integer, default=50)  # typical units stocked per day
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Relationships
    vendor: Mapped["Vendor"] = relationship(back_populates="products")
    sales_history: Mapped[list["SalesHistory"]] = relationship(back_populates="product", cascade="all, delete-orphan")
    listings: Mapped[list["Listing"]] = relationship(back_populates="product")


# ─── Sales History ───────────────────────────────────────

class SalesHistory(Base):
    __tablename__ = "sales_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    product_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False
    )
    date: Mapped[datetime] = mapped_column(Date, nullable=False, index=True)
    units_stocked: Mapped[int] = mapped_column(Integer, nullable=False)
    units_sold: Mapped[int] = mapped_column(Integer, nullable=False)
    surplus_units: Mapped[int] = mapped_column(Integer, nullable=False)  # stocked - sold
    day_of_week: Mapped[int] = mapped_column(Integer, nullable=False)  # 0=Mon, 6=Sun
    month: Mapped[int] = mapped_column(Integer, nullable=False)
    weather_temp: Mapped[float] = mapped_column(Float, nullable=False)  # °C
    is_holiday: Mapped[bool] = mapped_column(Boolean, default=False)
    local_event_proximity: Mapped[float] = mapped_column(Float, default=0.0)  # 0.0 to 1.0

    # Relationships
    product: Mapped["Product"] = relationship(back_populates="sales_history")


# ─── Listings ────────────────────────────────────────────

class Listing(Base):
    __tablename__ = "listings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    product_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False
    )
    vendor_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("vendors.id", ondelete="CASCADE"), nullable=False
    )
    predicted_surplus: Mapped[float] = mapped_column(Float, nullable=False)
    actual_surplus: Mapped[int | None] = mapped_column(Integer, nullable=True)
    original_price: Mapped[float] = mapped_column(Float, nullable=False)
    discount_price: Mapped[float] = mapped_column(Float, nullable=False)  # typically 40-60% off
    current_dynamic_price: Mapped[float | None] = mapped_column(Float, nullable=True)  # time-decay price
    weight_kg: Mapped[float] = mapped_column(Float, default=1.0)  # for CO2 calculation
    status: Mapped[ListingStatus] = mapped_column(
        SAEnum(ListingStatus), default=ListingStatus.active
    )
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    # Relationships
    product: Mapped["Product"] = relationship(back_populates="listings")
    vendor: Mapped["Vendor"] = relationship(back_populates="listings")
    claim: Mapped["Claim | None"] = relationship(back_populates="listing", uselist=False)
    payment: Mapped["Payment | None"] = relationship(back_populates="listing", uselist=False)


# ─── Claims ──────────────────────────────────────────────

class Claim(Base):
    __tablename__ = "claims"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    listing_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("listings.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    consumer_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    qr_code: Mapped[str | None] = mapped_column(Text, nullable=True)  # base64 encoded QR
    totp_secret: Mapped[str | None] = mapped_column(String(64), nullable=True)  # TOTP secret for rotating codes
    status: Mapped[ClaimStatus] = mapped_column(
        SAEnum(ClaimStatus), default=ClaimStatus.reserved
    )
    claimed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
    )
    picked_up_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    listing: Mapped["Listing"] = relationship(back_populates="claim")
    consumer: Mapped["User"] = relationship(back_populates="claims")
    delivery_mission: Mapped["DeliveryMission | None"] = relationship(back_populates="claim", uselist=False)


# ─── Delivery Missions ──────────────────────────────────

class DeliveryMission(Base):
    __tablename__ = "delivery_missions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    claim_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("claims.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    courier_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    status: Mapped[MissionStatus] = mapped_column(
        SAEnum(MissionStatus), default=MissionStatus.pending
    )
    courier_lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    courier_lng: Mapped[float | None] = mapped_column(Float, nullable=True)
    vendor_lat: Mapped[float] = mapped_column(Float, nullable=False)
    vendor_lng: Mapped[float] = mapped_column(Float, nullable=False)
    consumer_lat: Mapped[float] = mapped_column(Float, nullable=False)
    consumer_lng: Mapped[float] = mapped_column(Float, nullable=False)
    eta_minutes: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
    )
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    picked_up_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    claim: Mapped["Claim"] = relationship(back_populates="delivery_mission")
    courier: Mapped["User | None"] = relationship(back_populates="delivery_missions")


# ─── Payments ────────────────────────────────────────────

class Payment(Base):
    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    listing_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("listings.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    consumer_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    vendor_share: Mapped[float] = mapped_column(Float, nullable=False)  # 80%
    platform_fee: Mapped[float] = mapped_column(Float, nullable=False)  # 20%
    razorpay_order_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    razorpay_payment_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    payment_method: Mapped[str | None] = mapped_column(String(50), nullable=True)  # upi, card, etc.
    status: Mapped[PaymentStatus] = mapped_column(
        SAEnum(PaymentStatus), default=PaymentStatus.created
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
    )
    captured_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    refunded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    listing: Mapped["Listing"] = relationship(back_populates="payment")
