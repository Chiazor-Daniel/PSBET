"""
Leaderboard Routes
Extracted from server.py lines 3194-3214
"""
from fastapi import APIRouter, Depends
from motor.motor_asyncio import AsyncIOMotorDatabase
from typing import List
from app.api.dependencies import get_database
from app.models.user import LeaderboardEntry

router = APIRouter(prefix="/api", tags=["Leaderboard"])


@router.get("/leaderboard", response_model=List[LeaderboardEntry])
async def get_leaderboard(
    limit: int = 20,
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """
    Get leaderboard of top players
    Extracted from server.py lines 3194-3214
    """
    users = await db.users.find(
        {"total_wins": {"$gt": 0}},
        {"_id": 0, "password": 0, "hashed_password": 0}
    ).sort("total_earnings", -1).to_list(limit)
    
    leaderboard = []
    for i, user in enumerate(users):
        total_games = user.get("total_wins", 0) + user.get("total_losses", 0)
        win_rate = (user.get("total_wins", 0) / total_games * 100) if total_games > 0 else 0
        leaderboard.append(LeaderboardEntry(
            rank=i + 1,
            user_id=user["id"],
            username=user["username"],
            total_wins=user.get("total_wins", 0),
            total_losses=user.get("total_losses", 0),
            win_rate=round(win_rate, 1),
            total_earnings=user.get("total_earnings", 0.0)
        ))
    return leaderboard

