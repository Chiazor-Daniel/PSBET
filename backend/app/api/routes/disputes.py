"""
Dispute Routes
Extracted from server.py
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, UploadFile, File, Form
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.database import get_database
from app.services.dispute_service import DisputeService
from app.models.dispute import DisputeCreate, DisputeResponse
from app.api.dependencies import get_current_user

router = APIRouter(prefix="/api/disputes", tags=["Disputes"])


@router.post("", response_model=DisputeResponse)
async def create_dispute(
    dispute_data: DisputeCreate,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Create a dispute - extracted from server.py lines 2517-2521"""
    dispute_service = DisputeService(db)
    return await dispute_service.create_dispute(
        dispute_data,
        current_user["id"],
        current_user["username"]
    )


@router.get("", response_model=List[DisputeResponse])
async def get_disputes(
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Get user's disputes - extracted from server.py lines 2569-2572"""
    dispute_service = DisputeService(db)
    return await dispute_service.get_disputes(current_user["id"])


@router.get("/{dispute_id}", response_model=DisputeResponse)
async def get_dispute(
    dispute_id: str,
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Get a single dispute - extracted from server.py lines 2574-2578"""
    dispute_service = DisputeService(db)
    return await dispute_service.get_dispute(dispute_id)


@router.post("/{dispute_id}/submit-evidence")
async def submit_evidence(
    dispute_id: str,
    current_user: dict = Depends(get_current_user),
    description: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Submit evidence for dispute - extracted from server.py lines 2592-2596"""
    dispute_service = DisputeService(db)
    return await dispute_service.submit_evidence(
        dispute_id,
        current_user["id"],
        description,
        file
    )


@router.post("/{dispute_id}/trigger-ai-analysis")
async def trigger_ai_analysis(
    dispute_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Trigger AI analysis immediately - extracted from server.py lines 2666-2670"""
    dispute_service = DisputeService(db)
    return await dispute_service.trigger_ai_analysis(dispute_id)


@router.get("/matches/{match_id}/dispute")
async def get_dispute_for_match(
    match_id: str,
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Get dispute for a match - extracted from server.py lines 2781-2785"""
    dispute_service = DisputeService(db)
    dispute = await dispute_service.get_dispute_for_match(match_id)
    if not dispute:
        return {"message": "No dispute found for this match"}
    return dispute

