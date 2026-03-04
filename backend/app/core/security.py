"""
Security utilities for authentication and authorization
"""
import jwt
import bcrypt
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict
from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.core.config import settings
from app.core.database import get_database

security = HTTPBearer()


class SecurityManager:
    """Handles authentication and authorization"""
    
    @staticmethod
    def hash_password(password: str) -> str:
        """Hash a password using bcrypt"""
        return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    
    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """Verify a password against its hash"""
        return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))
    
    @staticmethod
    def create_token(user_id: str) -> str:
        """Create a JWT token for a user"""
        expiration = datetime.now(timezone.utc) + timedelta(hours=settings.JWT_EXPIRATION_HOURS)
        payload = {
            "user_id": user_id,
            "exp": expiration
        }
        return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    
    @staticmethod
    def decode_token(token: str) -> Dict:
        """Decode and validate a JWT token"""
        try:
            payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
            return payload
        except jwt.ExpiredSignatureError:
            raise HTTPException(status_code=401, detail="Token has expired")
        except jwt.InvalidTokenError:
            raise HTTPException(status_code=401, detail="Invalid token")


# Dependency for getting current user
async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> Dict:
    """Get current authenticated user"""
    token = credentials.credentials
    payload = SecurityManager.decode_token(token)
    user_id = payload.get("user_id")
    
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token payload")
    
    db = get_database()
    user = await db.users.find_one({"id": user_id}, {"_id": 0, "password": 0})
    
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    
    return user


# Dependency for admin authentication
async def get_admin_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> Dict:
    """Verify admin credentials"""
    token = credentials.credentials
    
    if token != settings.ADMIN_SECRET:
        raise HTTPException(status_code=403, detail="Invalid admin credentials")
    
    return {"role": "admin", "authenticated": True}


# Dependency for support staff authentication
async def get_support_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> Dict:
    """Verify support staff credentials"""
    token = credentials.credentials
    
    if token != settings.SUPPORT_SECRET:
        raise HTTPException(status_code=403, detail="Invalid support credentials")
    
    return {"role": "support", "authenticated": True}

