"""
Auth Pydantic Schemas — Request/Response models for authentication endpoints.
"""

from pydantic import BaseModel, EmailStr, Field
from app.models import UserRole


class UserCreate(BaseModel):
    """Registration request."""
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=72)
    full_name: str = Field(..., min_length=1, max_length=255)
    role: UserRole
    lat: float | None = None
    lng: float | None = None


class UserLogin(BaseModel):
    """Login request."""
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=72)


class Token(BaseModel):
    """JWT token response."""
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    """User profile response."""
    id: int
    email: str
    full_name: str
    role: UserRole
    lat: float | None
    lng: float | None
    is_active: bool

    model_config = {"from_attributes": True}


class VendorInfo(BaseModel):
    """Vendor profile attached to user response."""
    id: int
    business_name: str
    business_type: str
    address: str
    lat: float
    lng: float
    phone: str | None

    model_config = {"from_attributes": True}


class UserWithVendor(UserResponse):
    """User response with vendor info (for vendor users)."""
    vendor: VendorInfo | None = None
