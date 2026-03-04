"""Dispute-related Pydantic models"""
from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict


class DisputeCreate(BaseModel):
    """Model for creating a dispute"""
    match_id: str
    reason: str = Field(..., min_length=10)
    evidence: Optional[str] = None


class DisputeResponse(BaseModel):
    """Model for dispute data in responses"""
    model_config = ConfigDict(extra="ignore")
    
    id: str
    match_id: str
    reporter_id: str
    reporter_username: str
    reason: str
    evidence: Optional[str] = None
    status: str
    resolution: Optional[str] = None
    admin_notes: Optional[str] = None
    created_at: str


class DisputeResolution(BaseModel):
    """Model for admin dispute resolution"""
    winner_id: str
    admin_notes: str


class DisputeEvidenceSubmit(BaseModel):
    """Model for submitting dispute evidence"""
    dispute_id: str
    description: Optional[str] = None
    image_urls: List[str] = []


class AIDisputeResponse(BaseModel):
    """Model for AI dispute analysis response"""
    model_config = ConfigDict(extra="ignore")
    
    id: str
    match_id: str
    status: str
    player1_id: str
    player1_username: str
    player2_id: str
    player2_username: str
    player1_evidence: List[dict] = []
    player2_evidence: List[dict] = []
    evidence_deadline: Optional[str] = None
    ai_decision: Optional[str] = None
    ai_confidence: Optional[float] = None
    ai_reasoning: Optional[str] = None
    created_at: str

