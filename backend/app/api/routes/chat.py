"""
Chat Routes
Extracted from server.py
"""
from typing import List
from fastapi import APIRouter, Depends
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.database import get_database
from app.services.chat_service import ChatService
from app.models.chat import ChatMessage, ChatMessageResponse
from app.api.dependencies import get_current_user

router = APIRouter(prefix="/api/chat", tags=["Chat"])


@router.post("", response_model=ChatMessageResponse)
async def send_message(
    chat_data: ChatMessage,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Send a chat message - extracted from server.py lines 2358-2362"""
    chat_service = ChatService(db)
    return await chat_service.send_message(
        chat_data,
        current_user["id"],
        current_user["username"]
    )


@router.get("/{match_id}", response_model=List[ChatMessageResponse])
async def get_match_messages(
    match_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Get chat messages for a match - extracted from server.py lines 2364-2368"""
    chat_service = ChatService(db)
    return await chat_service.get_match_messages(match_id, current_user["id"])

