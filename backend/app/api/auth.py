"""
Authentication API Routes.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core import get_db, create_tokens_for_user, verify_token, TokenResponse
from app.models import User

router = APIRouter(prefix="/auth", tags=["authentication"])


class LoginRequest(BaseModel):
    """Login request schema."""
    email: EmailStr
    name: str | None = None


class RefreshRequest(BaseModel):
    """Refresh token request schema."""
    refresh_token: str


@router.post("/login", response_model=TokenResponse)
async def login(
    request: LoginRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Login or register a user and get access tokens.
    
    For development/demo purposes, this creates a user if they don't exist.
    In production, integrate with your SSO/OAuth provider.
    """
    # Check if user exists
    result = await db.execute(
        select(User).where(User.email == request.email)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        # Create new user (development only)
        user = User(
            email=request.email,
            name=request.name or request.email.split("@")[0],
            is_active=True
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)
    
    # Generate tokens
    return create_tokens_for_user(user.email, user.name)


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    request: RefreshRequest,
    db: AsyncSession = Depends(get_db)
):
    """Refresh access token using refresh token."""
    try:
        token_data = verify_token(request.refresh_token, token_type="refresh")
    except HTTPException:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token"
        )
    
    # Verify user still exists and is active
    result = await db.execute(
        select(User).where(User.email == token_data.email)
    )
    user = result.scalar_one_or_none()
    
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive"
        )
    
    # Generate new tokens
    return create_tokens_for_user(user.email, user.name)


@router.get("/me")
async def get_current_user_info(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(lambda: None)  # Will be replaced with actual dependency
):
    """Get current user information."""
    from app.core import get_current_user
    # This endpoint would be used with the actual get_current_user dependency
    pass
