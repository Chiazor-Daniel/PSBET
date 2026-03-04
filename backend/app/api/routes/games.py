"""
Games Routes
Extracted from server.py lines 1504-1531
"""
from fastapi import APIRouter
from app.core.constants import PS_GAMES

router = APIRouter(prefix="/api", tags=["Games"])


@router.get("/games")
async def get_games(popular_only: bool = False, platform: str = None):
    """
    Get all games, optionally filtered by popularity or platform
    Extracted from server.py lines 1504-1512
    """
    games = PS_GAMES
    if platform:
        games = [g for g in games if g.get("platform", "").lower() == platform.lower()]
    if popular_only:
        games = [g for g in games if g.get("popular", False)]
    return games


@router.get("/games/categories")
async def get_game_categories(platform: str = None):
    """
    Get games grouped by category, optionally filtered by platform
    Extracted from server.py lines 1514-1525
    """
    categories = {}
    for game in PS_GAMES:
        if platform and game.get("platform", "").lower() != platform.lower():
            continue
        cat = game["category"]
        if cat not in categories:
            categories[cat] = []
        categories[cat].append(game)
    return categories


@router.get("/games/platforms")
async def get_platforms():
    """
    Get list of available platforms
    Extracted from server.py lines 1527-1531
    """
    platforms = list(set(g.get("platform", "Unknown") for g in PS_GAMES))
    return sorted(platforms)

