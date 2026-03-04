"""
Support Routes
Extracted from server.py
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.config import settings
from app.core.database import get_database
from app.core.security import SecurityManager
from app.models.admin import SupportLogin
from app.api.dependencies import get_current_support

router = APIRouter(prefix="/api/support", tags=["Support"])


@router.post("/login")
async def support_login(login: SupportLogin):
    """Support login - extracted from server.py lines 1446-1452"""
    if login.secret != settings.SUPPORT_SECRET:
        raise HTTPException(status_code=401, detail="Invalid support secret")
    
    # Create support token
    token = SecurityManager.create_token("support_id_placeholder")
    return {"access_token": token, "token_type": "bearer"}


@router.get("/matches")
async def get_support_matches(
    status: Optional[str] = None,
    support: dict = Depends(get_current_support),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Get all matches for support review - extracted from server.py lines 3104-3127"""
    query = {}
    if status:
        query["status"] = status
    
    matches = await db.matches.find(query, {"_id": 0}).sort("created_at", -1).to_list(200)
    
    # Add message count for each match
    for match in matches:
        msg_count = await db.chat_messages.count_documents({"match_id": match["id"]})
        match["message_count"] = msg_count
        # Check if has images
        img_count = await db.chat_messages.count_documents({
            "match_id": match["id"],
            "message_type": "image"
        })
        match["image_count"] = img_count
    
    return matches


@router.get("/matches/{match_id}")
async def get_support_match_detail(
    match_id: str,
    support: dict = Depends(get_current_support),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Get detailed match info for support - extracted from server.py lines 3129-3169"""
    match = await db.matches.find_one({"id": match_id}, {"_id": 0})
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    
    # Get all chat messages
    messages = await db.chat_messages.find(
        {"match_id": match_id}, 
        {"_id": 0}
    ).sort("created_at", 1).to_list(500)
    
    # Get user info for participants
    creator = await db.users.find_one(
        {"id": match["creator_id"]}, 
        {"_id": 0, "password": 0}
    )
    opponent = None
    if match.get("opponent_id"):
        opponent = await db.users.find_one(
            {"id": match["opponent_id"]}, 
            {"_id": 0, "password": 0}
        )
    
    # Get disputes for this match
    disputes = await db.disputes.find(
        {"match_id": match_id}, 
        {"_id": 0}
    ).to_list(10)
    
    return {
        "match": match,
        "messages": messages,
        "creator": creator,
        "opponent": opponent,
        "disputes": disputes
    }


@router.get("/chat/{match_id}")
async def get_support_chat(
    match_id: str,
    support: dict = Depends(get_current_support),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Get chat messages for a match - extracted from server.py lines 3171-3181"""
    messages = await db.chat_messages.find(
        {"match_id": match_id}, 
        {"_id": 0}
    ).sort("created_at", 1).to_list(500)
    return messages

