"""Chat-related Pydantic models"""
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class ChatMessage(BaseModel):
    """Model for sending a chat message"""
    match_id: str
    message: str = Field(default="", max_length=500)
    image_url: Optional[str] = None
    message_type: str = Field(default="text", pattern="^(text|image|link)$")


class ChatMessageResponse(BaseModel):
    """Model for chat message in responses"""
    model_config = ConfigDict(extra="ignore")
    
    id: str
    match_id: str
    user_id: str
    username: str
    message: str
    image_url: Optional[str] = None
    message_type: str = "text"
    created_at: str

