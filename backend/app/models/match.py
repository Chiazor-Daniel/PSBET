"""Match-related Pydantic models"""
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class MatchCreate(BaseModel):
    """Model for creating a new match"""
    game_id: str
    bet_amount: float = Field(..., gt=0)
    match_type: str = Field(..., pattern="^(1v1|tournament)$")
    description: Optional[str] = None
    stream_url: Optional[str] = None


class MatchResponse(BaseModel):
    """Model for match data in responses"""
    model_config = ConfigDict(extra="ignore")
    
    id: str
    game_id: str
    game_name: str
    creator_id: str
    creator_username: str
    opponent_id: Optional[str] = None
    opponent_username: Optional[str] = None
    bet_amount: float
    match_type: str
    status: str
    winner_id: Optional[str] = None
    created_at: str
    description: Optional[str] = None
    stream_url: Optional[str] = None
    creator_ended_match: bool = False
    opponent_ended_match: bool = False


class ProofSubmission(BaseModel):
    """Model for submitting match result proof"""
    reported_winner: str  # 'self' or 'opponent'
    proof_url: Optional[str] = None
    proof_description: Optional[str] = None

