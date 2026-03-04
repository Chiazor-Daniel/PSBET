"""
Stats Routes
Extracted from server.py lines 4060-4072
"""
from fastapi import APIRouter, Depends
from motor.motor_asyncio import AsyncIOMotorDatabase
from app.api.dependencies import get_database

router = APIRouter(prefix="/api", tags=["Stats"])


@router.get("/stats")
async def get_platform_stats(db: AsyncIOMotorDatabase = Depends(get_database)):
    """
    Get platform statistics (public endpoint)
    Extracted from server.py lines 4060-4072
    """
    total_users = await db.users.count_documents({})
    total_matches = await db.matches.count_documents({})
    active_matches = await db.matches.count_documents({"status": {"$in": ["open", "in_progress"]}})
    total_tournaments = await db.tournaments.count_documents({})
    
    return {
        "total_users": total_users,
        "total_matches": total_matches,
        "active_matches": active_matches,
        "total_tournaments": total_tournaments
    }

