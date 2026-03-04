"""
Tournament Routes
Extracted from server.py
"""
from typing import Optional, List
from fastapi import APIRouter, Depends, Query, UploadFile, File, Form, HTTPException
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.database import get_database
from app.services.tournament_service import TournamentService
from app.services.dispute_service import DisputeService
from app.models.tournament import TournamentCreate, TournamentResponse
from app.api.dependencies import get_current_user

router = APIRouter(prefix="/api/tournaments", tags=["Tournaments"])


@router.post("", response_model=TournamentResponse)
async def create_tournament(
    tournament_data: TournamentCreate,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Create a new tournament - extracted from server.py lines 1852-1856"""
    tournament_service = TournamentService(db)
    return await tournament_service.create_tournament(
        tournament_data,
        current_user["id"],
        current_user["username"]
    )


@router.get("", response_model=List[TournamentResponse])
async def get_tournaments(
    status: Optional[str] = Query(None),
    game_id: Optional[str] = Query(None),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Get all tournaments with filters - extracted from server.py lines 1884-1888"""
    tournament_service = TournamentService(db)
    return await tournament_service.get_tournaments(status, game_id)


@router.get("/{tournament_id}", response_model=TournamentResponse)
async def get_tournament(
    tournament_id: str,
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Get a single tournament - extracted from server.py lines 1894-1898"""
    tournament_service = TournamentService(db)
    return await tournament_service.get_tournament(tournament_id)


@router.post("/{tournament_id}/join", response_model=TournamentResponse)
async def join_tournament(
    tournament_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Join a tournament - extracted from server.py lines 1901-1905"""
    tournament_service = TournamentService(db)
    return await tournament_service.join_tournament(
        tournament_id,
        current_user["id"],
        current_user["username"]
    )


@router.post("/{tournament_id}/cancel")
async def cancel_tournament(
    tournament_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Cancel a tournament - extracted from server.py lines 1934-1938"""
    tournament_service = TournamentService(db)
    return await tournament_service.cancel_tournament(tournament_id, current_user["id"])


@router.post("/{tournament_id}/start")
async def start_tournament(
    tournament_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Start a tournament and generate bracket - extracted from server.py lines 2121-2125"""
    tournament_service = TournamentService(db)
    return await tournament_service.start_tournament(tournament_id, current_user["id"])


@router.get("/{tournament_id}/bracket")
async def get_bracket(
    tournament_id: str,
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Get tournament bracket - extracted from server.py lines 2158-2162"""
    tournament_service = TournamentService(db)
    return await tournament_service.get_bracket(tournament_id)


@router.post("/{tournament_id}/matches/{match_id}/end")
async def end_bracket_match(
    tournament_id: str,
    match_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Signal that a tournament match has ended"""
    tournament_service = TournamentService(db)
    return await tournament_service.end_bracket_match(
        tournament_id,
        match_id,
        current_user["id"]
    )


@router.post("/{tournament_id}/matches/{match_id}/report")
async def report_bracket_match_result(
    tournament_id: str,
    match_id: str,
    reported_winner: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Report bracket match result - extracted from server.py lines 2202-2206"""
    tournament_service = TournamentService(db)
    return await tournament_service.report_bracket_match_result(
        tournament_id,
        match_id,
        current_user["id"],
        reported_winner
    )


@router.post("/{tournament_id}/matches/{match_id}/evidence")
async def submit_tournament_match_evidence(
    tournament_id: str,
    match_id: str,
    description: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Submit evidence for a disputed tournament match"""
    # Find the dispute for this match
    dispute = await db.tournament_disputes.find_one({
        "tournament_id": tournament_id,
        "match_id": match_id,
        "status": "evidence_collection"
    })
    
    if not dispute:
        raise HTTPException(status_code=404, detail="Active dispute not found for this match")
    
    dispute_service = DisputeService(db)
    return await dispute_service.submit_evidence(
        dispute["id"],
        current_user["id"],
        description,
        file,
        dispute_type="tournament"
    )


@router.post("/{tournament_id}/disputes/{dispute_id}/evidence")
async def submit_tournament_evidence(
    tournament_id: str,
    dispute_id: str,
    description: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Submit evidence for tournament dispute"""
    dispute_service = DisputeService(db)
    return await dispute_service.submit_evidence(
        dispute_id,
        current_user["id"],
        description,
        file,
        dispute_type="tournament"
    )

