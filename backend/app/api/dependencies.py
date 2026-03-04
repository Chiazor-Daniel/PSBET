"""
API Dependencies
Shared dependencies for route handlers
"""
from typing import Optional
from fastapi import Header, HTTPException, Depends
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.database import get_database
from app.core.security import SecurityManager
from app.core.utils import prepare_user_response, transform_document


async def get_current_user(
    authorization: Optional[str] = Header(None),
    db: AsyncIOMotorDatabase = Depends(get_database)
) -> dict:
    """
    Dependency to get current authenticated user
    Extracted from server.py token verification logic
    """
    if not authorization:
        raise HTTPException(status_code=401, detail="Authorization header missing")
    
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header format")
    
    token = authorization.replace("Bearer ", "")
    
    try:
        from bson import ObjectId
        payload = SecurityManager.decode_token(token)
        user_id = payload.get("user_id")

        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token payload")

        # Get user from database - try both id field and _id field
        user = await db.users.find_one({"id": user_id})
        if not user:
            # Try with _id if user_id looks like an ObjectId
            try:
                user = await db.users.find_one({"_id": ObjectId(user_id)})
            except:
                pass

        if not user:
            raise HTTPException(status_code=401, detail="User not found")

        # Transform user document
        user = prepare_user_response(user)
        return user
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Invalid token: {str(e)}")


async def get_current_admin(
    authorization: Optional[str] = Header(None),
    db: AsyncIOMotorDatabase = Depends(get_database)
) -> dict:
    """Dependency to get current authenticated admin"""
    if not authorization:
        raise HTTPException(status_code=401, detail="Authorization header missing")
    
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header format")
    
    token = authorization.replace("Bearer ", "")
    
    try:
        payload = SecurityManager.decode_token(token)
        admin_id = payload.get("admin_id")
        
        if not admin_id:
            raise HTTPException(status_code=401, detail="Invalid admin token")
        
        # Verify admin exists
        admin = await db.admins.find_one({"id": admin_id})
        if not admin:
            raise HTTPException(status_code=401, detail="Admin not found")

        # Transform admin document
        admin = transform_document(admin)
        return admin
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Invalid token: {str(e)}")


async def get_current_support(
    authorization: Optional[str] = Header(None),
    db: AsyncIOMotorDatabase = Depends(get_database)
) -> dict:
    """Dependency to get current authenticated support user"""
    if not authorization:
        raise HTTPException(status_code=401, detail="Authorization header missing")
    
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header format")
    
    token = authorization.replace("Bearer ", "")
    
    try:
        payload = SecurityManager.decode_token(token)
        support_id = payload.get("support_id")
        
        if not support_id:
            raise HTTPException(status_code=401, detail="Invalid support token")
        
        # Verify support user exists
        support = await db.support_users.find_one({"id": support_id})
        if not support:
            raise HTTPException(status_code=401, detail="Support user not found")

        # Transform support document
        support = transform_document(support)
        return support
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Invalid token: {str(e)}")

