"""
Match Service
Handles 1v1 match operations - extracted from server.py
"""
import uuid
import asyncio
import logging
from datetime import datetime, timezone, timedelta
from typing import List, Optional, Dict
from fastapi import HTTPException
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.config import settings
from app.core.constants import get_game_name
from app.core.utils import prepare_match_response, transform_documents
from app.models.match import MatchCreate, MatchResponse, ProofSubmission
from app.websocket.manager import manager
from app.services.stream_service import get_stream_service

logger = logging.getLogger(__name__)

# Constants from server.py
PLATFORM_FEE_PERCENT = 0.10
RESULT_RESPONSE_WAIT_MINUTES = 40
DISPUTE_EVIDENCE_WINDOW_HOURS = 1


class MatchService:
    """Service for match operations"""
    
    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
    
    async def create_match(self, match_data: MatchCreate, user_id: str, username: str) -> MatchResponse:
        """Create a new 1v1 match - extracted from server.py lines 1536-1567"""
        # Check balance - try both id and _id fields
        user = await self.db.users.find_one({"id": user_id})
        if not user:
            try:
                from bson import ObjectId
                user = await self.db.users.find_one({"_id": ObjectId(user_id)})
            except:
                pass

        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        if user.get("wallet_balance", 0) < match_data.bet_amount:
            raise HTTPException(status_code=400, detail="Insufficient balance")
        
        match_id = str(uuid.uuid4())
        match_doc = {
            "id": match_id,
            "game_id": match_data.game_id,
            "game_name": get_game_name(match_data.game_id),
            "creator_id": user_id,
            "creator_username": username,
            "opponent_id": None,
            "opponent_username": None,
            "bet_amount": match_data.bet_amount,
            "match_type": match_data.match_type,
            "status": "open",
            "winner_id": None,
            "description": match_data.description,
            "stream_url": match_data.stream_url,
            "creator_proof": None,
            "opponent_proof": None,
            "creator_reported_winner": None,
            "opponent_reported_winner": None,
            "platform_fee": 0.0,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        # Deduct bet amount from creator - use the correct query field
        update_query = {"id": user_id}
        if "_id" in user and "id" not in user:
            update_query = {"_id": user["_id"]}

        await self.db.users.update_one(
            update_query,
            {"$inc": {"wallet_balance": -match_data.bet_amount}}
        )
        
        await self.db.matches.insert_one(match_doc)
        
        # Broadcast to lobby
        await manager.broadcast_to_lobby("lobby_update", {"match_id": match_id, "action": "created"})
        
        logger.info(f"Match created: {match_id} by {username}")

        # Transform and return
        match_doc = prepare_match_response(match_doc)
        return MatchResponse(**match_doc)
    
    async def get_matches(self, status: Optional[str] = None, game_id: Optional[str] = None) -> List[MatchResponse]:
        """Get all active matches with optional filters - extracted from server.py lines 1569-1577"""
        query = {
            "status": {"$in": ["open", "in_progress"]}  # Exclude cancelled/abandoned by default
        }
        
        # Override if specific status requested
        if status:
            query["status"] = status
        
        if game_id:
            query["game_id"] = game_id
        
        matches = await self.db.matches.find(query).sort("created_at", -1).to_list(100)
        # Transform all matches
        matches = [prepare_match_response(m) for m in matches]
        return [MatchResponse(**m) for m in matches]
    
    async def get_match(self, match_id: str) -> MatchResponse:
        """Get a single match by ID - extracted from server.py lines 1579-1584"""
        match = await self.db.matches.find_one({"id": match_id})
        if not match:
            raise HTTPException(status_code=404, detail="Match not found")
        # Transform match
        match = prepare_match_response(match)
        return MatchResponse(**match)
    
    async def get_my_matches(self, user_id: str) -> List[MatchResponse]:
        """Get all matches for a user - extracted from server.py lines 1842-1848"""
        matches = await self.db.matches.find(
            {"$or": [{"creator_id": user_id}, {"opponent_id": user_id}]}
        ).sort("created_at", -1).to_list(100)
        # Transform all matches
        matches = [prepare_match_response(m) for m in matches]
        return [MatchResponse(**m) for m in matches]
    
    async def cancel_match(self, match_id: str, user_id: str) -> Dict:
        """Cancel an open match - extracted from server.py lines 1823-1838"""
        match = await self.db.matches.find_one({"id": match_id}, {"_id": 0})
        if not match:
            raise HTTPException(status_code=404, detail="Match not found")
        if match["status"] != "open":
            raise HTTPException(status_code=400, detail="Can only cancel open matches")
        if match["creator_id"] != user_id:
            raise HTTPException(status_code=403, detail="Not the creator")
        
        # Refund bet amount to creator
        await self.db.users.update_one(
            {"id": user_id},
            {"$inc": {"wallet_balance": match["bet_amount"]}}
        )
        
        await self.db.matches.update_one(
            {"id": match_id},
            {"$set": {"status": "cancelled"}}
        )
        
        # Notify match room (anyone currently looking at it)
        await manager.notify_match(match_id, "match_cancelled", {
            "match_id": match_id,
            "message": "Match has been cancelled by the creator"
        })
        
        # Broadcast to lobby
        await manager.broadcast_to_lobby("lobby_update", {"match_id": match_id, "action": "cancelled"})

        logger.info(f"Match cancelled: {match_id} - Refunded ${match['bet_amount']} to user {user_id}")
        return {
            "status": "success",
            "message": "Match cancelled",
            "refunded_amount": match["bet_amount"]
        }

    async def auto_cancel_expired_matches(self) -> int:
        """Auto-cancel matches that have been open for 24+ hours and refund stakes"""
        from datetime import timedelta
        
        cutoff_time = datetime.now(timezone.utc) - timedelta(hours=24)
        
        # Find old open matches without opponent
        expired = await self.db.matches.find({
            "status": "open",
            "opponent_id": None,
            "created_at": {"$lt": cutoff_time.isoformat()}
        }).to_list(1000)
        
        refunded_count = 0
        for match in expired:
            # Refund creator
            await self.db.users.update_one(
                {"id": match["creator_id"]},
                {"$inc": {"wallet_balance": match["bet_amount"]}}
            )
            
            # Cancel match
            await self.db.matches.update_one(
                {"id": match["id"]},
                {"$set": {"status": "cancelled"}}
            )
            
            logger.info(f"Auto-cancelled match {match['id']} - Refunded ${match['bet_amount']}")
            refunded_count += 1
        
        # Also refund abandoned in_progress matches (no results submitted for 7 days)
        abandoned_cutoff = datetime.now(timezone.utc) - timedelta(days=7)
        abandoned = await self.db.matches.find({
            "status": "in_progress",
            "creator_reported_winner": None,
            "opponent_reported_winner": None,
            "created_at": {"$lt": abandoned_cutoff.isoformat()}
        }).to_list(1000)
        
        for match in abandoned:
            # Refund both players equally
            total = match["bet_amount"] * 2
            refund_each = total / 2
            
            await self.db.users.update_one(
                {"id": match["creator_id"]},
                {"$inc": {"wallet_balance": refund_each}}
            )
            
            await self.db.users.update_one(
                {"id": match["opponent_id"]},
                {"$inc": {"wallet_balance": refund_each}}
            )
            
            # Mark as drawn/cancelled
            await self.db.matches.update_one(
                {"id": match["id"]},
                {"$set": {"status": "abandoned", "winner_id": "draw"}}
            )
            
            logger.info(f"Auto-refunded abandoned match {match['id']} - Each player refunded ${refund_each}")
            refunded_count += 1
        
        return refunded_count

    async def join_match(self, match_id: str, user_id: str, username: str) -> MatchResponse:
        """Join an open match - extracted from server.py lines 1586-1632"""
        match = await self.db.matches.find_one({"id": match_id}, {"_id": 0})
        if not match:
            raise HTTPException(status_code=404, detail="Match not found")
        
        # Check match status with specific error messages
        if match["status"] == "cancelled":
            raise HTTPException(status_code=400, detail="This match was cancelled and funds were refunded")
        elif match["status"] == "abandoned":
            raise HTTPException(status_code=400, detail="This match was abandoned and funds were refunded")
        elif match["status"] == "completed":
            raise HTTPException(status_code=400, detail="This match is already completed")
        elif match["status"] != "open":
            raise HTTPException(status_code=400, detail=f"Match is {match['status']} and cannot be joined")
        
        if match["creator_id"] == user_id:
            raise HTTPException(status_code=400, detail="Cannot join your own match")

        # Check balance - try both id and _id fields
        user = await self.db.users.find_one({"id": user_id})
        if not user:
            try:
                from bson import ObjectId
                user = await self.db.users.find_one({"_id": ObjectId(user_id)})
            except:
                pass

        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        if user.get("wallet_balance", 0) < match["bet_amount"]:
            raise HTTPException(status_code=400, detail="Insufficient balance")

        # Deduct bet amount - use the correct query field and ATOMIC check
        update_query = {"id": user_id}
        if "_id" in user and "id" not in user:
            update_query = {"_id": user["_id"]}

        # Attempt atomic deduction
        deduction_result = await self.db.users.update_one(
            {**update_query, "wallet_balance": {"$gte": match["bet_amount"]}},
            {"$inc": {"wallet_balance": -match["bet_amount"]}}
        )
        
        if deduction_result.modified_count == 0:
            raise HTTPException(status_code=400, detail="Insufficient balance or account update error")

        # Update match ATOMICALLY to prevent race condition
        match_result = await self.db.matches.update_one(
            {"id": match_id, "status": "open"},
            {"$set": {
                "opponent_id": user_id,
                "opponent_username": username,
                "status": "in_progress",
                "joined_at": datetime.now(timezone.utc).isoformat()
            }}
        )

        if match_result.modified_count == 0:
            # REFUND if match was joined by someone else in the millisecond between check and update
            await self.db.users.update_one(
                update_query,
                {"$inc": {"wallet_balance": match["bet_amount"]}}
            )
            raise HTTPException(status_code=400, detail="Match no longer available or already joined")

        # Start AI Spectator if stream URL exists
        if match.get("stream_url"):
            stream_service = get_stream_service(self.db)
            await stream_service.start_monitoring(match_id)

        # Send WebSocket notification to creator and all in match room
        notification_data = {
            "match_id": match_id,
            "opponent_username": username,
            "game_name": match["game_name"],
            "status": "in_progress"
        }
        
        await manager.notify_user(match["creator_id"], "match_joined", notification_data)
        await manager.notify_match(match_id, "match_update", notification_data)

        # Broadcast to lobby
        await manager.broadcast_to_lobby("lobby_update", {"match_id": match_id, "action": "joined"})

        logger.info(f"User {username} joined match {match_id}")

        updated = await self.db.matches.find_one({"id": match_id})
        # Transform match
        updated = prepare_match_response(updated)
        return MatchResponse(**updated)

    async def end_match(self, match_id: str, user_id: str) -> Dict:
        """User signals that the match has ended - both must click to see result popup"""
        match = await self.db.matches.find_one({"id": match_id}, {"_id": 0})
        if not match:
            raise HTTPException(status_code=404, detail="Match not found")
        
        # Check match status
        if match["status"] == "cancelled":
            raise HTTPException(status_code=400, detail="Match was cancelled")
        elif match["status"] == "abandoned":
            raise HTTPException(status_code=400, detail="Match was abandoned")
        elif match["status"] != "in_progress":
            raise HTTPException(status_code=400, detail="Match not in progress")

        is_creator = user_id == match["creator_id"]
        is_opponent = user_id == match.get("opponent_id")

        field = "creator_ended_match" if is_creator else "opponent_ended_match"
        await self.db.matches.update_one({"id": match_id}, {"$set": {field: True}})

        # Reload to check both
        match = await self.db.matches.find_one({"id": match_id}, {"_id": 0})
        both_ended = match.get("creator_ended_match") and match.get("opponent_ended_match")

        if both_ended:
            await manager.notify_match(match_id, "show_result_popup", {"match_id": match_id})
        else:
            # Notify the other player that this player has ended
            await manager.notify_match(match_id, "match_ended_signal", {
                "match_id": match_id,
                "user_id": user_id,
                "is_creator": is_creator
            })

        return {
            "message": "Match ended signaled",
            "both_ended": both_ended
        }

    async def complete_match(self, match_id: str, winner_id: str):
        """Complete match and distribute winnings - extracted from server.py lines 1758-1821"""
        match = await self.db.matches.find_one({"id": match_id}, {"_id": 0})
        if not match:
            return

        total_pot = match["bet_amount"] * 2
        platform_fee = total_pot * PLATFORM_FEE_PERCENT
        winner_prize = total_pot - platform_fee

        loser_id = match["creator_id"] if winner_id == match["opponent_id"] else match["opponent_id"]

        # Update match
        await self.db.matches.update_one(
            {"id": match_id},
            {"$set": {
                "status": "completed",
                "winner_id": winner_id,
                "platform_fee": platform_fee,
                "completed_at": datetime.now(timezone.utc).isoformat()
            }}
        )

        # Update winner
        await self.db.users.update_one(
            {"id": winner_id},
            {"$inc": {"wallet_balance": winner_prize, "total_wins": 1, "total_earnings": winner_prize}}
        )

        # Update loser
        await self.db.users.update_one(
            {"id": loser_id},
            {"$inc": {"total_losses": 1}}
        )

        # Record platform earnings
        await self.db.platform_earnings.insert_one({
            "id": str(uuid.uuid4()),
            "match_id": match_id,
            "amount": platform_fee,
            "type": "match_fee",
            "created_at": datetime.now(timezone.utc).isoformat()
        })

        logger.info(f"Match completed: {match_id}, winner: {winner_id}, prize: {winner_prize}")

    async def complete_match_from_dispute(self, match_id: str, winner_id: str, resolution_notes: str):
        """Complete match after dispute resolution - extracted from server.py lines 1275-1316"""
        match = await self.db.matches.find_one({"id": match_id}, {"_id": 0})
        if not match:
            return

        loser_id = match["opponent_id"] if winner_id == match["creator_id"] else match["creator_id"]
        total_pot = match["bet_amount"] * 2
        platform_fee = total_pot * PLATFORM_FEE_PERCENT
        winner_prize = total_pot - platform_fee

        # Update winner
        await self.db.users.update_one(
            {"id": winner_id},
            {"$inc": {"wallet_balance": winner_prize, "total_earnings": winner_prize, "total_wins": 1}}
        )

        # Update loser
        await self.db.users.update_one(
            {"id": loser_id},
            {"$inc": {"total_losses": 1}}
        )

        # Update match
        await self.db.matches.update_one(
            {"id": match_id},
            {"$set": {
                "status": "completed",
                "winner_id": winner_id,
                "resolution_notes": resolution_notes,
                "platform_fee": platform_fee,
                "completed_at": datetime.now(timezone.utc).isoformat()
            }}
        )

        # Record platform earnings
        await self.db.platform_earnings.insert_one({
            "id": str(uuid.uuid4()),
            "match_id": match_id,
            "amount": platform_fee,
            "type": "match_fee",
            "created_at": datetime.now(timezone.utc).isoformat()
        })

        logger.info(f"Match completed from dispute: {match_id}, winner: {winner_id}")

    async def submit_match_result(
        self,
        match_id: str,
        submission: ProofSubmission,
        user_id: str,
        username: str
    ) -> Dict:
        """
        Submit match result - extracted from server.py lines 1636-1756
        If both players agree, match completes. If disagree, creates dispute.
        """
        match = await self.db.matches.find_one({"id": match_id}, {"_id": 0})
        if not match:
            raise HTTPException(status_code=404, detail="Match not found")
        
        # Check match status
        if match["status"] == "cancelled":
            raise HTTPException(status_code=400, detail="Match was cancelled - cannot submit results")
        elif match["status"] == "abandoned":
            raise HTTPException(status_code=400, detail="Match was abandoned - refunds have been issued")
        elif match["status"] == "completed":
            raise HTTPException(status_code=400, detail="Match is already completed")
        elif match["status"] != "in_progress":
            raise HTTPException(status_code=400, detail=f"Cannot submit results for {match['status']} match")

        # Verify user is a participant
        is_creator = user_id == match["creator_id"]
        is_opponent = user_id == match.get("opponent_id")

        if not is_creator and not is_opponent:
            raise HTTPException(status_code=403, detail="Not a participant in this match")

        # Determine reported winner ID
        if submission.reported_winner == "self":
            reported_winner_id = user_id
        elif submission.reported_winner == "opponent":
            reported_winner_id = match["opponent_id"] if is_creator else match["creator_id"]
        else:
            raise HTTPException(status_code=400, detail="Invalid reported_winner value")

        # Update match with submission
        update_data = {}
        current_time = datetime.now(timezone.utc).isoformat()

        if is_creator:
            update_data["creator_reported_winner"] = reported_winner_id
            update_data["creator_proof"] = submission.proof_url or submission.proof_description
            update_data["creator_submitted_at"] = current_time
        else:
            update_data["opponent_reported_winner"] = reported_winner_id
            update_data["opponent_proof"] = submission.proof_url or submission.proof_description
            update_data["opponent_submitted_at"] = current_time

        # Track first submission for 5-minute auto-payout timer
        is_first_submission = not match.get("first_result_submitted_at")
        if is_first_submission:
            update_data["first_result_submitted_at"] = current_time
            update_data["first_reporter_id"] = user_id
            update_data["first_reported_winner"] = reported_winner_id

        await self.db.matches.update_one({"id": match_id}, {"$set": update_data})

        # Notify match room about result submission
        await manager.notify_match(match_id, "result_submitted", {
            "match_id": match_id,
            "user_id": user_id,
            "reported_winner": reported_winner_id,
            "is_first": is_first_submission
        })

        # Reload match
        match = await self.db.matches.find_one({"id": match_id}, {"_id": 0})

        # Check if both players have submitted
        creator_winner = match.get("creator_reported_winner")
        opponent_winner = match.get("opponent_reported_winner")

        if creator_winner and opponent_winner:
            if creator_winner == opponent_winner:
                # Both agree - complete match
                await self.complete_match(match_id, creator_winner)
                return {"message": "Both players agree! Match completed.", "status": "completed"}
            else:
                # Disagree - create dispute (AI Mode)
                dispute_id = str(uuid.uuid4())
                evidence_deadline = (datetime.now(timezone.utc) + timedelta(hours=DISPUTE_EVIDENCE_WINDOW_HOURS)).isoformat()

                dispute_doc = {
                    "id": dispute_id,
                    "match_id": match_id,
                    "match_type": "1v1",
                    "player1_id": match["creator_id"],
                    "player1_username": match["creator_username"],
                    "player1_reported_winner": creator_winner,
                    "player1_evidence": [],
                    "player2_id": match["opponent_id"],
                    "player2_username": match["opponent_username"],
                    "player2_reported_winner": opponent_winner,
                    "player2_evidence": [],
                    "status": "evidence_collection",
                    "evidence_deadline": evidence_deadline,
                    "created_at": current_time
                }

                await self.db.disputes.insert_one(dispute_doc)
                await self.db.matches.update_one({"id": match_id}, {"$set": {"status": "disputed"}})

                # Notify users to upload evidence
                await manager.notify_match(match_id, "enter_ai_mode", {
                    "match_id": match_id,
                    "dispute_id": dispute_id,
                    "reason": "Conflicting results reported"
                })

                logger.info(f"Dispute created for match {match_id}: {dispute_id}")

                return {
                    "message": "Results conflict! Entering AI Mode. Please upload victory screenshots.",
                    "dispute_id": dispute_id,
                    "evidence_deadline": evidence_deadline,
                    "status": "evidence_collection"
                }

        # If first submission, schedule the 5-minute auto-payout
        if is_first_submission:
            asyncio.create_task(self._process_auto_payout_after_timeout(match_id))

        return {"message": "Result submitted. Opponent has 5 minutes to respond or you win automatically."}

    async def _process_auto_payout_after_timeout(self, match_id: str):
        """Wait 5 minutes and auto-payout if opponent hasn't responded"""
        await asyncio.sleep(300) # 5 minutes
        
        match = await self.db.matches.find_one({"id": match_id}, {"_id": 0})
        if not match or match["status"] != "in_progress":
            return # Already completed or disputed
            
        creator_winner = match.get("creator_reported_winner")
        opponent_winner = match.get("opponent_reported_winner")
        
        # If only one has submitted, auto-payout to that reported winner
        if (creator_winner and not opponent_winner):
            logger.info(f"Auto-payout match {match_id} to {creator_winner} (Opponent timeout)")
            await self.complete_match(match_id, creator_winner)
            await manager.notify_match(match_id, "match_auto_completed", {
                "match_id": match_id,
                "winner_id": creator_winner,
                "reason": "Opponent failed to report result within 5 minutes"
            })
        elif (opponent_winner and not creator_winner):
            logger.info(f"Auto-payout match {match_id} to {opponent_winner} (Creator timeout)")
            await self.complete_match(match_id, opponent_winner)
            await manager.notify_match(match_id, "match_auto_completed", {
                "match_id": match_id,
                "winner_id": opponent_winner,
                "reason": "Creator failed to report result within 5 minutes"
            })

    async def get_match_result_status(self, match_id: str, user_id: str) -> Dict:
        """Get result submission status with 40-minute timer - extracted from server.py lines 2795-2834"""
        match = await self.db.matches.find_one({"id": match_id}, {"_id": 0})
        if not match:
            raise HTTPException(status_code=404, detail="Match not found")

        if user_id not in [match["creator_id"], match.get("opponent_id")]:
            raise HTTPException(status_code=403, detail="Not a participant")

        is_creator = user_id == match["creator_id"]

        result = {
            "match_id": match_id,
            "status": match["status"],
            "creator_submitted": bool(match.get("creator_reported_winner")),
            "opponent_submitted": bool(match.get("opponent_reported_winner")),
            "user_has_submitted": bool(match.get("creator_reported_winner") if is_creator else match.get("opponent_reported_winner")),
            "opponent_has_submitted": bool(match.get("opponent_reported_winner") if is_creator else match.get("creator_reported_winner"))
        }

        # Calculate 40-minute timer
        first_submitted_at = match.get("first_result_submitted_at")
        if first_submitted_at and (result["creator_submitted"] != result["opponent_submitted"]):
            first_time = datetime.fromisoformat(first_submitted_at.replace('Z', '+00:00'))
            deadline = first_time + timedelta(minutes=RESULT_RESPONSE_WAIT_MINUTES)
            now = datetime.now(timezone.utc)

            time_remaining = (deadline - now).total_seconds()
            result["time_remaining_seconds"] = max(0, int(time_remaining))
            result["response_deadline"] = deadline.isoformat()

            # Suggest dispute if timer expired and current user submitted but opponent hasn't
            if time_remaining <= 0 and result["user_has_submitted"] and not result["opponent_has_submitted"]:
                result["suggest_dispute"] = True

        return result

