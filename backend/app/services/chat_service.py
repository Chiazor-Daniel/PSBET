"""
Chat Service
Handles match chat messages
"""
import uuid
import logging
from datetime import datetime, timezone
from typing import List, Dict
from fastapi import HTTPException
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.utils import transform_document, transform_documents
from app.models.chat import ChatMessage, ChatMessageResponse
from app.websocket.manager import manager

logger = logging.getLogger(__name__)


class ChatService:
    """Service for chat operations"""
    
    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
    
    async def send_message(
        self,
        chat_data: ChatMessage,
        user_id: str,
        username: str
    ) -> ChatMessageResponse:
        """
        Send a chat message in a match
        
        Args:
            chat_data: Chat message data
            user_id: Sender's user ID
            username: Sender's username
            
        Returns:
            ChatMessageResponse with message details
            
        Raises:
            HTTPException: If match not found or user not a participant
        """
        # Verify match exists
        match = await self.db.matches.find_one({"id": chat_data.match_id}, {"_id": 0})
        if not match:
            raise HTTPException(status_code=404, detail="Match not found")
        
        # Verify user is a participant
        if user_id not in [match["creator_id"], match.get("opponent_id")]:
            raise HTTPException(status_code=403, detail="Not a participant in this match")
        
        # Validate message content
        if not chat_data.message and not chat_data.image_url:
            raise HTTPException(status_code=400, detail="Message or image is required")
        
        # Create message document
        message_id = str(uuid.uuid4())
        message_doc = {
            "id": message_id,
            "match_id": chat_data.match_id,
            "user_id": user_id,
            "username": username,
            "message": chat_data.message,
            "image_url": chat_data.image_url,
            "message_type": chat_data.message_type,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        # Save to database
        await self.db.chat_messages.insert_one(message_doc)
        
        # Broadcast to match participants via WebSocket
        await manager.broadcast_to_match(chat_data.match_id, {
            "type": "new_message",
            "data": message_doc
        })

        logger.info(f"Chat message sent in match {chat_data.match_id} by {username}")

        # Transform and return
        message_doc = transform_document(message_doc)
        return ChatMessageResponse(**message_doc)
    
    async def get_match_messages(self, match_id: str, user_id: str) -> List[ChatMessageResponse]:
        """
        Get all messages for a match
        
        Args:
            match_id: Match ID
            user_id: Requesting user's ID
            
        Returns:
            List of chat messages
            
        Raises:
            HTTPException: If match not found or user not a participant
        """
        # Verify match exists and user is participant
        match = await self.db.matches.find_one({"id": match_id}, {"_id": 0})
        if not match:
            raise HTTPException(status_code=404, detail="Match not found")
        
        if user_id not in [match["creator_id"], match.get("opponent_id")]:
            raise HTTPException(status_code=403, detail="Not a participant in this match")
        
        # Get messages
        messages = await self.db.chat_messages.find(
            {"match_id": match_id}
        ).sort("created_at", 1).to_list(1000)

        # Transform all messages
        messages = transform_documents(messages)
        return [ChatMessageResponse(**msg) for msg in messages]

