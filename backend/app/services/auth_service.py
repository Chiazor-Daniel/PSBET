"""
Authentication Service
Handles user registration, login, password reset
"""
import uuid
import asyncio
import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, Optional
from fastapi import HTTPException
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.security import SecurityManager
from app.core.database import get_database
from app.core.utils import prepare_user_response, transform_document
from app.models.user import UserCreate, UserLogin, UserResponse, TokenResponse
from app.services.email_service import EmailService

logger = logging.getLogger(__name__)


class AuthService:
    """Service for authentication operations"""
    
    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
    
    async def register_user(self, user_data: UserCreate) -> TokenResponse:
        """
        Register a new user
        
        Args:
            user_data: User registration data
            
        Returns:
            TokenResponse with access token and user data
            
        Raises:
            HTTPException: If username or email already exists
        """
        # Normalize email for case-insensitive comparison
        normalized_email = user_data.email.lower().strip()
        
        # Check if username exists
        existing_user = await self.db.users.find_one({"username": user_data.username})
        if existing_user:
            raise HTTPException(status_code=400, detail="Username already taken")
        
        # Check if email exists (case-insensitive)
        existing_email = await self.db.users.find_one({
            "email": {"$regex": f"^{normalized_email}$", "$options": "i"}
        })
        if existing_email:
            raise HTTPException(status_code=400, detail="Email already registered")
        
        # Create user document
        user_id = str(uuid.uuid4())
        user_doc = {
            "id": user_id,
            "username": user_data.username,
            "email": normalized_email,
            "hashed_password": SecurityManager.hash_password(user_data.password),
            "psn_id": user_data.psn_id,
            "wallet_balance": 0.0,
            "total_wins": 0,
            "total_losses": 0,
            "total_earnings": 0.0,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        try:
            await self.db.users.insert_one(user_doc)
            logger.info(f"User registered successfully: {user_data.username} ({user_id})")
        except Exception as e:
            logger.error(f"Database error during registration: {str(e)}")
            raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
        
        # Send welcome email asynchronously
        asyncio.create_task(EmailService.send_registration_email(normalized_email, user_data.username))
        
        # Create token
        token = SecurityManager.create_token(user_id)

        # Prepare response - transform user document
        user_response = prepare_user_response(user_doc)
        return TokenResponse(access_token=token, user=UserResponse(**user_response))
    
    async def login_user(self, credentials: UserLogin) -> TokenResponse:
        """
        Authenticate user and return token
        
        Args:
            credentials: User login credentials
            
        Returns:
            TokenResponse with access token and user data
            
        Raises:
            HTTPException: If credentials are invalid
        """
        # Normalize email for case-insensitive login
        normalized_email = credentials.email.lower().strip()
        
        # Find user (case-insensitive email)
        user = await self.db.users.find_one({
            "email": {"$regex": f"^{normalized_email}$", "$options": "i"}
        })

        if not user or not SecurityManager.verify_password(credentials.password, user["hashed_password"]):
            raise HTTPException(status_code=401, detail="Invalid credentials")

        # Transform user document before accessing fields
        user = transform_document(user)

        logger.info(f"User logged in: {user['username']} ({user['id']})")
        
        # Send login notification asynchronously
        asyncio.create_task(EmailService.send_login_notification(user["email"], user["username"]))
        
        # Create token
        token = SecurityManager.create_token(user["id"])

        # Prepare response - transform user document
        user_response = prepare_user_response(user)
        return TokenResponse(access_token=token, user=UserResponse(**user_response))
    
    async def request_password_reset(self, email: str) -> bool:
        """
        Send password reset email
        
        Args:
            email: User's email address
            
        Returns:
            True if email was sent (or user not found - for security)
        """
        normalized_email = email.lower().strip()
        
        # Find user
        user = await self.db.users.find_one({
            "email": {"$regex": f"^{normalized_email}$", "$options": "i"}
        })
        
        if not user:
            # Don't reveal if email exists
            logger.warning(f"Password reset requested for non-existent email: {email}")
            return True
        
        # Generate reset token (valid for 1 hour)
        reset_token = SecurityManager.create_token(user["id"])
        
        # Store reset token in database
        await self.db.password_resets.insert_one({
            "user_id": user["id"],
            "token": reset_token,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "expires_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
            "used": False
        })
        
        # Send reset email
        await EmailService.send_password_reset_email(user["email"], reset_token)
        logger.info(f"Password reset email sent to: {user['email']}")
        
        return True
    
    async def reset_password(self, token: str, new_password: str) -> bool:
        """
        Reset user password with token
        
        Args:
            token: Reset token
            new_password: New password
            
        Returns:
            True if password was reset
            
        Raises:
            HTTPException: If token is invalid or expired
        """
        # Verify token
        try:
            payload = SecurityManager.decode_token(token)
            user_id = payload.get("user_id")
        except HTTPException:
            raise HTTPException(status_code=400, detail="Invalid or expired reset token")
        
        # Check if token exists and is not used
        reset_record = await self.db.password_resets.find_one({
            "token": token,
            "user_id": user_id,
            "used": False
        })
        
        if not reset_record:
            raise HTTPException(status_code=400, detail="Invalid or already used reset token")
        
        # Update password
        hashed_password = SecurityManager.hash_password(new_password)
        await self.db.users.update_one(
            {"id": user_id},
            {"$set": {"password": hashed_password}}
        )
        
        # Mark token as used
        await self.db.password_resets.update_one(
            {"token": token},
            {"$set": {"used": True}}
        )
        
        logger.info(f"Password reset successful for user: {user_id}")
        return True

