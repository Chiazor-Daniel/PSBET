"""Tournament-related Pydantic models"""
from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict


class TournamentCreate(BaseModel):
    """Model for creating a new tournament"""
    name: str
    game_id: str
    entry_fee: float = Field(..., gt=0)
    max_participants: int = Field(..., ge=4, le=64)
    description: Optional[str] = None
    start_time: Optional[str] = None


class BracketMatch(BaseModel):
    """Model for a bracket match in a tournament"""
    model_config = ConfigDict(extra="ignore")
    
    id: str
    tournament_id: str
    round_number: int
    match_number: int
    player1_id: Optional[str] = None
    player1_username: Optional[str] = None
    player2_id: Optional[str] = None
    player2_username: Optional[str] = None
    winner_id: Optional[str] = None
    status: str
    created_at: str


class TournamentResponse(BaseModel):
    """Model for tournament data in responses"""
    model_config = ConfigDict(extra="ignore")
    
    id: str
    name: str
    game_id: str
    game_name: str
    creator_id: str
    creator_username: Optional[str] = None
    entry_fee: float
    prize_pool: float
    max_participants: int
    current_participants: int
    status: str
    winner_id: Optional[str] = None
    winner_username: Optional[str] = None
    created_at: str
    description: Optional[str] = None
    start_time: Optional[str] = None
    participants: List[dict] = []
    bracket_matches: List[BracketMatch] = []

