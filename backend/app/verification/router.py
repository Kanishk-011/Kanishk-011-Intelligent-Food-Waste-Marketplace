"""
Verification Router — Secure pickup verification with TOTP and GPS.
"""

from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from pydantic import BaseModel, Field

from app.core.database import get_db
from app.core.security import get_current_user, require_vendor, require_consumer
from app.models import User, Claim, ClaimStatus
from app.verification.service import (
    get_current_totp,
    get_totp_time_remaining,
    verify_vendor_scan,
    confirm_consumer_pickup,
)

router = APIRouter(prefix="/verification", tags=["Verification & Security"])


class ScanRequest(BaseModel):
    claim_id: int
    totp_code: str = Field(..., min_length=6, max_length=6)


class PickupConfirmRequest(BaseModel):
    claim_id: int
    lat: float = Field(..., ge=-90, le=90)
    lng: float = Field(..., ge=-180, le=180)


@router.get("/totp/{claim_id}")
async def get_totp_code(
    claim_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """
    Get current TOTP code for a claim. Only accessible by the consumer who owns the claim.
    Code rotates every 30 seconds.
    """
    result = await db.execute(
        select(Claim).where(Claim.id == claim_id)
    )
    claim = result.scalar_one_or_none()

    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    if claim.consumer_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your claim")
    if not claim.totp_secret:
        raise HTTPException(status_code=400, detail="No TOTP secret for this claim")

    code = get_current_totp(claim.totp_secret)
    time_remaining = get_totp_time_remaining()

    return {
        "code": code,
        "time_remaining_seconds": time_remaining,
        "interval": 30,
        "message": f"Show this code to the vendor. It expires in {time_remaining}s.",
    }


@router.post("/scan")
async def vendor_scan(
    data: ScanRequest,
    current_user: Annotated[User, Depends(require_vendor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """
    Vendor scans/enters the consumer's TOTP code.
    Validates the code against the stored secret.
    """
    return await verify_vendor_scan(db, data.claim_id, data.totp_code)


@router.post("/confirm-pickup")
async def consumer_confirm_pickup(
    data: PickupConfirmRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """
    Consumer confirms pickup. GPS must show they are at the vendor's location (within 100m).
    This is the second step of two-way verification.
    """
    result = await db.execute(
        select(Claim).where(Claim.id == data.claim_id)
    )
    claim = result.scalar_one_or_none()
    if not claim or claim.consumer_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your claim")

    return await confirm_consumer_pickup(db, data.claim_id, data.lat, data.lng)


@router.get("/status/{claim_id}")
async def get_verification_status(
    claim_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Get the current verification status of a claim."""
    result = await db.execute(
        select(Claim)
        .options(
            selectinload(Claim.listing),
        )
        .where(Claim.id == claim_id)
    )
    claim = result.scalar_one_or_none()

    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")

    return {
        "claim_id": claim.id,
        "status": claim.status.value,
        "has_totp": claim.totp_secret is not None,
        "verified_at": claim.verified_at.isoformat() if claim.verified_at else None,
        "picked_up_at": claim.picked_up_at.isoformat() if claim.picked_up_at else None,
    }
