"""
Admin Routes
Extracted from server.py
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.config import settings
from app.core.database import get_database
from app.core.security import SecurityManager
from app.models.admin import AdminLogin
from app.models.dispute import DisputeResolution
from app.api.dependencies import get_current_admin

router = APIRouter(prefix="/api/admin", tags=["Admin"])


@router.post("/login")
async def admin_login(login: AdminLogin):
    """Admin login - extracted from server.py lines 1437-1442"""
    if login.secret != settings.ADMIN_SECRET:
        raise HTTPException(status_code=401, detail="Invalid admin secret")
    
    # Create admin token
    token = SecurityManager.create_token("admin_id_placeholder")
    return {"access_token": token, "token_type": "bearer"}


@router.get("/stats")
async def get_admin_stats(
    admin: dict = Depends(get_current_admin),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Get platform statistics - extracted from server.py lines 2838-2868"""
    total_users = await db.users.count_documents({})
    total_matches = await db.matches.count_documents({})
    completed_matches = await db.matches.count_documents({"status": "completed"})
    pending_disputes = await db.disputes.count_documents({"status": "pending"})
    
    # Calculate total platform earnings
    earnings_cursor = db.platform_earnings.aggregate([
        {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
    ])
    earnings_list = await earnings_cursor.to_list(1)
    total_earnings = earnings_list[0]["total"] if earnings_list else 0
    
    return {
        "total_users": total_users,
        "total_matches": total_matches,
        "completed_matches": completed_matches,
        "pending_disputes": pending_disputes,
        "total_earnings": total_earnings
    }


@router.get("/users")
async def get_all_users(
    admin: dict = Depends(get_current_admin),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Get all users - extracted from server.py lines 3081-3085"""
    users = await db.users.find({}, {"_id": 0, "password": 0}).sort("created_at", -1).to_list(500)
    return users


@router.get("/matches")
async def get_all_matches(
    admin: dict = Depends(get_current_admin),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Get all matches for admin"""
    matches = await db.matches.find({}, {"_id": 0}).sort("created_at", -1).to_list(200)
    return matches


@router.get("/disputes")
async def get_all_disputes(
    admin: dict = Depends(get_current_admin),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Get all disputes - extracted from server.py lines 2871-2875"""
    disputes = await db.disputes.find({}, {"_id": 0}).sort("created_at", -1).to_list(100)
    return disputes


@router.get("/disputes/{dispute_id}")
async def get_dispute_detail(
    dispute_id: str,
    admin: dict = Depends(get_current_admin),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Get detailed dispute info - extracted from server.py lines 2877-2889"""
    dispute = await db.disputes.find_one({"id": dispute_id}, {"_id": 0})
    if not dispute:
        raise HTTPException(status_code=404, detail="Dispute not found")
    
    match = await db.matches.find_one({"id": dispute["match_id"]}, {"_id": 0})
    
    return {
        "dispute": dispute,
        "match": match
    }


@router.post("/disputes/{dispute_id}/resolve")
async def resolve_dispute(
    dispute_id: str,
    resolution: DisputeResolution,
    admin: dict = Depends(get_current_admin),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Admin resolves a dispute - extracted from server.py lines 2891-2922"""
    from app.services.match_service import MatchService
    
    dispute = await db.disputes.find_one({"id": dispute_id}, {"_id": 0})
    if not dispute:
        raise HTTPException(status_code=404, detail="Dispute not found")
    
    match = await db.matches.find_one({"id": dispute["match_id"]}, {"_id": 0})
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    
    if resolution.winner_id not in [match["creator_id"], match["opponent_id"]]:
        raise HTTPException(status_code=400, detail="Invalid winner ID")
    
    # Complete the match with admin decision
    match_service = MatchService(db)
    await match_service.complete_match_from_dispute(
        dispute["match_id"],
        resolution.winner_id,
        f"Admin Decision: {resolution.admin_notes}"
    )
    
    # Update dispute
    await db.disputes.update_one(
        {"id": dispute_id},
        {"$set": {
            "status": "resolved",
            "resolution": f"Winner: {resolution.winner_id}",
            "admin_notes": resolution.admin_notes
        }}
    )
    
    return {"message": "Dispute resolved", "winner_id": resolution.winner_id}


@router.get("/earnings")
async def get_platform_earnings(
    admin: dict = Depends(get_current_admin),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Get platform earnings history - extracted from server.py lines 2924-2928"""
    earnings = await db.platform_earnings.find({}, {"_id": 0}).sort("created_at", -1).to_list(100)
    return earnings


@router.get("/earnings/summary")
async def get_earnings_summary(
    admin: dict = Depends(get_current_admin),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Get total platform earnings - extracted from server.py lines 2930-2954"""
    # Total earnings
    earnings_cursor = db.platform_earnings.aggregate([
        {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
    ])
    earnings_list = await earnings_cursor.to_list(1)
    total_earnings = earnings_list[0]["total"] if earnings_list else 0

    # Total withdrawn
    withdrawn_cursor = db.admin_withdrawals.aggregate([
        {"$match": {"status": "completed"}},
        {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
    ])
    withdrawn_list = await withdrawn_cursor.to_list(1)
    total_withdrawn = withdrawn_list[0]["total"] if withdrawn_list else 0

    available_balance = total_earnings - total_withdrawn

    return {
        "total_earnings": total_earnings,
        "total_withdrawn": total_withdrawn,
        "available_balance": available_balance
    }


@router.get("/crypto/deposits")
async def get_all_crypto_deposits(
    admin: dict = Depends(get_current_admin),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Get all crypto deposits - extracted from server.py lines 3744-3748"""
    deposits = await db.crypto_deposits.find({}, {"_id": 0}).sort("created_at", -1).to_list(100)
    return deposits


@router.get("/crypto/withdrawals")
async def get_pending_withdrawals(
    admin: dict = Depends(get_current_admin),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Get all withdrawal requests - extracted from server.py lines 3620-3627"""
    withdrawals = await db.crypto_withdrawals.find({}, {"_id": 0}).sort("created_at", -1).to_list(100)
    return withdrawals

