"""
Auth Service — Business logic for user registration and authentication.
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from fastapi import HTTPException, status

from app.models import User, UserRole
from app.core.security import hash_password, verify_password, create_access_token
from app.auth.schemas import UserCreate, UserLogin, Token


async def register_user(db: AsyncSession, data: UserCreate) -> User:
    """
    Register a new user. Checks for duplicate email.
    Returns the created User object.
    """
    # Check if email already exists
    result = await db.execute(select(User).where(User.email == data.email))
    existing = result.scalar_one_or_none()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    user = User(
        email=data.email,
        password_hash=hash_password(data.password),
        full_name=data.full_name,
        role=data.role,
        lat=data.lat,
        lng=data.lng,
    )
    db.add(user)
    await db.flush()
    return user


async def authenticate_user(db: AsyncSession, data: UserLogin) -> Token:
    """
    Authenticate a user by email/password and return a JWT token.
    """
    result = await db.execute(select(User).where(User.email == data.email))
    user = result.scalar_one_or_none()

    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated",
        )

    access_token = create_access_token(data={"sub": str(user.id), "role": user.role.value})
    return Token(access_token=access_token)


async def get_user_with_vendor(db: AsyncSession, user_id: int) -> User:
    """Get a user with eagerly-loaded vendor relationship."""
    result = await db.execute(
        select(User)
        .options(selectinload(User.vendor))
        .where(User.id == user_id)
    )
    return result.scalar_one_or_none()
