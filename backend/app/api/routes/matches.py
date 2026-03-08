"""
Match Routes
Extracted from server.py
"""
from typing import Optional, List
from fastapi import APIRouter, Depends, Query
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.database import get_database
from app.services.match_service import MatchService
from app.services.stream_service import get_stream_service
from app.models.match import MatchCreate, MatchResponse, ProofSubmission
from app.api.dependencies import get_current_user

router = APIRouter(prefix="/api/matches", tags=["Matches"])


@router.post("", response_model=MatchResponse)
async def create_match(
    match_data: MatchCreate,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Create a new match - extracted from server.py lines 1535-1539"""
    match_service = MatchService(db)
    return await match_service.create_match(
        match_data,
        current_user["id"],
        current_user["username"]
    )


@router.get("", response_model=List[MatchResponse])
async def get_matches(
    status: Optional[str] = Query(None),
    game_id: Optional[str] = Query(None),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Get all matches with filters - extracted from server.py lines 1541-1545"""
    match_service = MatchService(db)
    return await match_service.get_matches(status, game_id)


@router.get("/my", response_model=List[MatchResponse])
async def get_my_matches(
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Get current user's matches - extracted from server.py lines 1547-1551"""
    match_service = MatchService(db)
    return await match_service.get_my_matches(current_user["id"])


@router.get("/{match_id}", response_model=MatchResponse)
async def get_match(
    match_id: str,
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Get a single match - extracted from server.py lines 1553-1557"""
    match_service = MatchService(db)
    return await match_service.get_match(match_id)


@router.get("/{match_id}/spectator-frame")
async def get_spectator_frame(
    match_id: str,
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Get the latest captured frame from the AI spectator"""
    stream_service = get_stream_service(db)
    frame = await stream_service.get_latest_frame(match_id)
    return {"frame": frame}


@router.post("/{match_id}/join", response_model=MatchResponse)
async def join_match(
    match_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Join an open match - extracted from server.py lines 1586-1590"""
    match_service = MatchService(db)
    return await match_service.join_match(
        match_id,
        current_user["id"],
        current_user["username"]
    )


@router.post("/{match_id}/cancel")
async def cancel_match(
    match_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Cancel a match and refund your stake"""
    match_service = MatchService(db)
    return await match_service.cancel_match(match_id, current_user["id"])


@router.post("/maintenance/auto-cancel-expired")
async def auto_cancel_expired_matches(
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Admin endpoint: Auto-cancel matches open for 24+ hours and refund stakes"""
    match_service = MatchService(db)
    count = await match_service.auto_cancel_expired_matches()
    return {
        "status": "success",
        "auto_cancelled": count,
        "message": f"Auto-cancelled {count} matches and refunded stakes"
    }


@router.post("/{match_id}/end")
async def end_match(
    match_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Signal that the match has ended"""
    match_service = MatchService(db)
    return await match_service.end_match(match_id, current_user["id"])


@router.post("/{match_id}/submit-result")
async def submit_match_result(
    match_id: str,
    submission: ProofSubmission,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Submit match result - extracted from server.py lines 1636-1640"""
    match_service = MatchService(db)
    return await match_service.submit_match_result(
        match_id,
        submission,
        current_user["id"],
        current_user["username"]
    )


@router.get("/{match_id}/result-status")
async def get_match_result_status(
    match_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Get match result submission status - extracted from server.py lines 2795-2799"""
    match_service = MatchService(db)
    return await match_service.get_match_result_status(match_id, current_user["id"])

