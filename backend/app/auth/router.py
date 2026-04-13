"""
Auth Router — Registration, login, and user profile endpoints.
"""

from typing import Annotated
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models import User
from app.auth.schemas import UserCreate, UserLogin, Token, UserResponse, UserWithVendor
from app.auth.service import register_user, authenticate_user, get_user_with_vendor

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserResponse, status_code=201)
async def register(
    data: UserCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Register a new vendor or consumer account."""
    user = await register_user(db, data)
    return user


@router.post("/login", response_model=Token)
async def login(
    data: UserLogin,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Login and receive a JWT access token."""
    return await authenticate_user(db, data)


@router.get("/me", response_model=UserWithVendor)
async def get_me(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Get the current authenticated user's profile (with vendor info if applicable)."""
    user = await get_user_with_vendor(db, current_user.id)
    return user
