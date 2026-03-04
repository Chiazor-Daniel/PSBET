"""
Authentication Routes
Extracted from server.py
"""
from fastapi import APIRouter, Depends, HTTPException
from motor.motor_asyncio import AsyncIOMotorDatabase
from typing import Optional

from app.core.database import get_database
from app.services.auth_service import AuthService
from app.models.user import (
    UserCreate,
    UserLogin,
    UserResponse,
    TokenResponse,
    ForgotPasswordRequest,
    ResetPasswordRequest
)
from app.api.dependencies import get_current_user
from app.core.utils import prepare_user_response

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse)
async def register(
    user_data: UserCreate,
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Register a new user - extracted from server.py lines 3082-3086"""
    auth_service = AuthService(db)
    return await auth_service.register_user(user_data)


@router.post("/login", response_model=TokenResponse)
async def login(
    credentials: UserLogin,
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Login user - extracted from server.py lines 3088-3092"""
    auth_service = AuthService(db)
    return await auth_service.login_user(credentials)


@router.post("/forgot-password")
async def forgot_password(
    request: ForgotPasswordRequest,
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Request password reset - extracted from server.py lines 3094-3098"""
    auth_service = AuthService(db)
    success = await auth_service.request_password_reset(request.email)
    if success:
        return {"message": "Password reset email sent"}
    raise HTTPException(status_code=400, detail="Failed to send reset email")


@router.post("/reset-password")
async def reset_password(
    request: ResetPasswordRequest,
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Reset password with token - extracted from server.py lines 3100-3104"""
    auth_service = AuthService(db)
    success = await auth_service.reset_password(request.token, request.new_password)
    if success:
        return {"message": "Password reset successful"}
    raise HTTPException(status_code=400, detail="Invalid or expired reset token")


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: dict = Depends(get_current_user)
):
    """Get current user info - extracted from server.py lines 3106-3109"""
    return UserResponse(**current_user)


@router.put("/profile", response_model=UserResponse)
async def update_profile(
    psn_id: Optional[str] = None,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """
    Update user profile
    Extracted from server.py lines 4046-4056
    """
    updates = {}
    if psn_id is not None:
        updates["psn_id"] = psn_id

    if updates:
        await db.users.update_one({"id": current_user["id"]}, {"$set": updates})

    # Get updated user
    user = await db.users.find_one({"id": current_user["id"]})
    if not user:
        # Try with _id if user_id looks like an ObjectId
        try:
            from bson import ObjectId
            user = await db.users.find_one({"_id": ObjectId(current_user["id"])})
        except:
            pass

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return prepare_user_response(user)
