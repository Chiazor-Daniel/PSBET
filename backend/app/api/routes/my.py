"""
My Routes - User-specific endpoints
Extracted from server.py
"""
from typing import List
from fastapi import APIRouter, Depends
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.database import get_database
from app.services.match_service import MatchService
from app.models.match import MatchResponse
from app.api.dependencies import get_current_user

router = APIRouter(prefix="/api/my", tags=["My"])


@router.get("/matches", response_model=List[MatchResponse])
async def get_my_matches(
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Get current user's matches - extracted from server.py lines 1842-1848"""
    match_service = MatchService(db)
    return await match_service.get_my_matches(current_user["id"])

