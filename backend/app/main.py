"""
Food Waste Marketplace — FastAPI Application Entry Point.

Assembles all routers, configures CORS, WebSocket, background tasks,
and manages startup/shutdown events.
"""

import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.database import init_db, close_db

# Import routers
from app.auth.router import router as auth_router
from app.predictions.router import router as predictions_router
from app.listings.router import router as listings_router
from app.claims.router import router as claims_router
from app.dashboard.routes import impact_router, vendor_router
from app.payments.router import router as payments_router
from app.delivery.router import router as delivery_router
from app.pricing.router import router as pricing_router
from app.geofencing.router import router as geofencing_router
from app.verification.router import router as verification_router

# WebSocket manager
from app.delivery.websocket import tracking_manager

# Background tasks
from app.pricing.background import price_decay_loop

settings = get_settings()


# ─── Lifespan (Startup/Shutdown) ─────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifecycle: DB init + ML model loading + background tasks."""
    # Startup
    print("[START] Starting Food Waste Marketplace API v2.0...")
    await init_db()
    print("[OK] Database initialized")

    # Pre-load ML model
    try:
        from ml.predictor import get_predictor
        get_predictor()
        print("[OK] ML model loaded")
    except FileNotFoundError:
        print("[WARN] ML model not found -- run train_model.py first")

    # Start background pricing decay task
    pricing_task = asyncio.create_task(price_decay_loop())
    print("[OK] Dynamic pricing background task started (15-min interval)")

    yield

    # Shutdown
    pricing_task.cancel()
    try:
        await pricing_task
    except asyncio.CancelledError:
        pass
    await close_db()
    print("[STOP] Server shut down")


# ─── App Factory ─────────────────────────────────────────

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "🍽️ Intelligent Food Waste Marketplace API v2.0 — "
        "Real-time logistics, dynamic pricing, secure payments, "
        "geofencing, and TOTP-verified pickups."
    ),
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# ─── CORS ────────────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Register Routers ───────────────────────────────────

# Core
app.include_router(auth_router)
app.include_router(predictions_router)
app.include_router(listings_router)
app.include_router(claims_router)
app.include_router(impact_router)
app.include_router(vendor_router)

# Feature 1: Logistics
app.include_router(delivery_router)

# Feature 2: Dynamic Pricing
app.include_router(pricing_router)

# Feature 3: Payments
app.include_router(payments_router)

# Feature 4: Geofencing
app.include_router(geofencing_router)

# Feature 5: Verification
app.include_router(verification_router)


# ─── WebSocket Endpoint (Delivery Tracking) ─────────────

@app.websocket("/ws/track/{mission_id}")
async def websocket_track(websocket: WebSocket, mission_id: int):
    """
    WebSocket endpoint for real-time delivery tracking.
    Consumers connect here to receive live courier position updates.
    """
    await tracking_manager.connect(websocket, mission_id)
    try:
        while True:
            # Keep connection alive, listen for client messages
            data = await websocket.receive_text()
            # Clients can send heartbeats or requests
    except WebSocketDisconnect:
        tracking_manager.disconnect(websocket, mission_id)


# ─── Root Health Check ───────────────────────────────────

@app.get("/", tags=["Health"])
async def root():
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "features": [
            "Real-Time Logistics & GPS Tracking",
            "Dynamic Race-the-Clock Pricing",
            "Production-Grade Payments & Split Payouts",
            "Smart Proximity Geofencing",
            "Secure TOTP Verification & Fraud Prevention",
        ],
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"])
async def health():
    return {"status": "ok"}
