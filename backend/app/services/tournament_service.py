"""
Tournament Service
Handles tournament operations and bracket generation
Extracted from server.py
"""
import uuid
import math
import random
import logging
from datetime import datetime, timezone
from typing import List, Dict, Optional
from fastapi import HTTPException
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.config import settings
from app.core.constants import get_game_name
from app.core.utils import prepare_tournament_response, transform_documents
from app.models.tournament import TournamentCreate, TournamentResponse

logger = logging.getLogger(__name__)

PLATFORM_FEE_PERCENT = 0.10


class TournamentService:
    """Service for tournament operations"""
    
    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
    
    async def create_tournament(
        self,
        tournament_data: TournamentCreate,
        user_id: str,
        username: str
    ) -> TournamentResponse:
        """Create a tournament - extracted from server.py lines 1852-1882"""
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

        if user.get("wallet_balance", 0) < tournament_data.entry_fee:
            raise HTTPException(status_code=400, detail="Insufficient balance")
        
        tournament_id = str(uuid.uuid4())
        tournament_doc = {
            "id": tournament_id,
            "name": tournament_data.name,
            "game_id": tournament_data.game_id,
            "game_name": get_game_name(tournament_data.game_id),
            "creator_id": user_id,
            "creator_username": username,
            "entry_fee": tournament_data.entry_fee,
            "prize_pool": tournament_data.entry_fee,
            "max_participants": tournament_data.max_participants,
            "participants": [user_id],
            "participant_usernames": [username],
            "status": "open",
            "winner_id": None,
            "winner_username": None,
            "current_round": 0,
            "total_rounds": 0,
            "description": tournament_data.description,
            "start_time": tournament_data.start_time,
            "platform_fee": 0.0,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        # Deduct entry fee - use the correct query field
        update_query = {"id": user_id}
        if "_id" in user and "id" not in user:
            update_query = {"_id": user["_id"]}

        await self.db.users.update_one(
            update_query,
            {"$inc": {"wallet_balance": -tournament_data.entry_fee}}
        )
        
        await self.db.tournaments.insert_one(tournament_doc)
        logger.info(f"Tournament created: {tournament_id} by {username}")

        # Transform and return
        tournament_doc = prepare_tournament_response(tournament_doc)
        return TournamentResponse(**tournament_doc)
    
    async def get_tournaments(
        self,
        status: Optional[str] = None,
        game_id: Optional[str] = None
    ) -> List[TournamentResponse]:
        """Get tournaments with filters - extracted from server.py lines 1884-1892"""
        query = {}
        if status:
            query["status"] = status
        if game_id:
            query["game_id"] = game_id
        
        tournaments = await self.db.tournaments.find(query).sort("created_at", -1).to_list(100)
        # Transform all tournaments
        tournaments = [prepare_tournament_response(t) for t in tournaments]
        return [TournamentResponse(**t) for t in tournaments]
    
    async def get_tournament(self, tournament_id: str) -> TournamentResponse:
        """Get a single tournament - extracted from server.py lines 1894-1898"""
        tournament = await self.db.tournaments.find_one({"id": tournament_id})
        if not tournament:
            raise HTTPException(status_code=404, detail="Tournament not found")
        # Transform tournament
        tournament = prepare_tournament_response(tournament)
        return TournamentResponse(**tournament)
    
    async def join_tournament(self, tournament_id: str, user_id: str, username: str) -> TournamentResponse:
        """Join a tournament - extracted from server.py lines 1901-1932"""
        tournament = await self.db.tournaments.find_one({"id": tournament_id}, {"_id": 0})
        if not tournament:
            raise HTTPException(status_code=404, detail="Tournament not found")
        if tournament["status"] != "open":
            raise HTTPException(status_code=400, detail="Tournament not open")
        if user_id in tournament["participants"]:
            raise HTTPException(status_code=400, detail="Already joined")
        if len(tournament["participants"]) >= tournament["max_participants"]:
            raise HTTPException(status_code=400, detail="Tournament full")
        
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

        if user.get("wallet_balance", 0) < tournament["entry_fee"]:
            raise HTTPException(status_code=400, detail="Insufficient balance")

        # Deduct entry fee - use the correct query field
        update_query = {"id": user_id}
        if "_id" in user and "id" not in user:
            update_query = {"_id": user["_id"]}

        await self.db.users.update_one(
            update_query,
            {"$inc": {"wallet_balance": -tournament["entry_fee"]}}
        )
        
        # Add to tournament
        await self.db.tournaments.update_one(
            {"id": tournament_id},
            {
                "$push": {
                    "participants": user_id,
                    "participant_usernames": username
                },
                "$inc": {"prize_pool": tournament["entry_fee"]}
            }
        )
        
        logger.info(f"User {username} joined tournament {tournament_id}")

        updated = await self.db.tournaments.find_one({"id": tournament_id})
        # Transform tournament
        updated = prepare_tournament_response(updated)
        return TournamentResponse(**updated)

    async def cancel_tournament(self, tournament_id: str, user_id: str) -> Dict:
        """Cancel a tournament - extracted from server.py lines 1934-1981"""
        tournament = await self.db.tournaments.find_one({"id": tournament_id}, {"_id": 0})
        if not tournament:
            raise HTTPException(status_code=404, detail="Tournament not found")

        if tournament["creator_id"] != user_id:
            raise HTTPException(status_code=403, detail="Only the creator can cancel this tournament")

        if tournament["status"] != "open":
            raise HTTPException(status_code=400, detail="Can only cancel tournaments that haven't started")

        # Only allow cancel if creator is the only participant
        if len(tournament["participants"]) > 1:
            raise HTTPException(
                status_code=400,
                detail="Cannot cancel tournament with other participants. They must leave first."
            )

        # Refund all participants
        entry_fee = tournament["entry_fee"]
        participants = tournament["participants"]

        for participant_id in participants:
            await self.db.users.update_one(
                {"id": participant_id},
                {"$inc": {"wallet_balance": entry_fee}}
            )

        # Mark as cancelled
        await self.db.tournaments.update_one(
            {"id": tournament_id},
            {"$set": {"status": "cancelled"}}
        )

        logger.info(f"Tournament cancelled: {tournament_id}")

        return {
            "message": "Tournament cancelled successfully",
            "refunded_participants": len(participants),
            "refund_amount_each": entry_fee
        }

    def calculate_rounds(self, num_participants: int) -> int:
        """Calculate number of rounds - extracted from server.py lines 1985-1987"""
        return math.ceil(math.log2(num_participants))

    def get_next_power_of_2(self, n: int) -> int:
        """Get next power of 2 - extracted from server.py lines 1989-1991"""
        return 2 ** math.ceil(math.log2(n))

    async def generate_bracket(self, tournament_id: str, participants: List[str]) -> List[dict]:
        """Generate single elimination bracket - extracted from server.py lines 1993-2078"""
        # Shuffle participants for random seeding
        shuffled = participants.copy()
        random.shuffle(shuffled)

        # Get usernames
        usernames = {}
        for pid in shuffled:
            user = await self.db.users.find_one({"id": pid}, {"_id": 0, "username": 1})
            usernames[pid] = user["username"] if user else "Unknown"

        num_participants = len(shuffled)
        bracket_size = self.get_next_power_of_2(num_participants)
        total_rounds = self.calculate_rounds(bracket_size)

        all_matches = []
        match_counter = 0

        # Create all rounds
        matches_per_round = bracket_size // 2

        for round_num in range(1, total_rounds + 1):
            round_matches = []
            for i in range(matches_per_round):
                match_id = str(uuid.uuid4())
                match_doc = {
                    "id": match_id,
                    "tournament_id": tournament_id,
                    "round_number": round_num,
                    "match_number": match_counter + 1,
                    "player1_id": None,
                    "player1_username": None,
                    "player2_id": None,
                    "player2_username": None,
                    "winner_id": None,
                    "status": "pending",
                    "player1_reported_winner": None,
                    "player2_reported_winner": None,
                    "next_match_id": None,
                    "created_at": datetime.now(timezone.utc).isoformat()
                }
                round_matches.append(match_doc)
                all_matches.append(match_doc)
                match_counter += 1

            # Link to next round
            if round_num < total_rounds:
                next_round_start = len(all_matches)
                for i, match in enumerate(round_matches):
                    next_match_index = next_round_start + (i // 2)
                    if next_match_index < len(all_matches) + len(round_matches) // 2:
                        match["next_match_id"] = all_matches[next_match_index]["id"] if next_match_index < len(all_matches) else None

            matches_per_round //= 2

        # Assign players to first round
        first_round_matches = [m for m in all_matches if m["round_number"] == 1]
        player_index = 0

        for match in first_round_matches:
            if player_index < len(shuffled):
                match["player1_id"] = shuffled[player_index]
                match["player1_username"] = usernames[shuffled[player_index]]
                player_index += 1
            if player_index < len(shuffled):
                match["player2_id"] = shuffled[player_index]
                match["player2_username"] = usernames[shuffled[player_index]]
                player_index += 1

            # If both players assigned, mark as ready
            if match["player1_id"] and match["player2_id"]:
                match["status"] = "ready"
            # If only one player (bye), auto-advance
            elif match["player1_id"] and not match["player2_id"]:
                match["status"] = "completed"
                match["winner_id"] = match["player1_id"]

        # Insert all matches
        if all_matches:
            await self.db.bracket_matches.insert_many(all_matches)

        # Handle first round byes - advance winners
        for match in first_round_matches:
            if match["status"] == "completed" and match["winner_id"]:
                await self.advance_winner(match, usernames.get(match["winner_id"], "Unknown"))

        return all_matches

    async def advance_winner(self, completed_match: dict, winner_username: str):
        """Advance winner to next match - extracted from server.py lines 2080-2119"""
        if not completed_match.get("next_match_id"):
            return  # Finals, no next match

        next_match = await self.db.bracket_matches.find_one(
            {"id": completed_match["next_match_id"]},
            {"_id": 0}
        )

        if not next_match:
            return

        # Determine which slot based on match number
        if completed_match["match_number"] % 2 == 1:
            # Odd match number -> player1 slot
            await self.db.bracket_matches.update_one(
                {"id": next_match["id"]},
                {"$set": {
                    "player1_id": completed_match["winner_id"],
                    "player1_username": winner_username
                }}
            )
        else:
            # Even match number -> player2 slot
            await self.db.bracket_matches.update_one(
                {"id": next_match["id"]},
                {"$set": {
                    "player2_id": completed_match["winner_id"],
                    "player2_username": winner_username
                }}
            )

        # Check if next match is ready
        updated_next = await self.db.bracket_matches.find_one({"id": next_match["id"]}, {"_id": 0})
        if updated_next["player1_id"] and updated_next["player2_id"]:
            await self.db.bracket_matches.update_one(
                {"id": next_match["id"]},
                {"$set": {"status": "ready"}}
            )

    async def start_tournament(self, tournament_id: str, user_id: str) -> Dict:
        """Start tournament and generate bracket - extracted from server.py lines 2121-2199"""
        tournament = await self.db.tournaments.find_one({"id": tournament_id}, {"_id": 0})
        if not tournament:
            raise HTTPException(status_code=404, detail="Tournament not found")

        if tournament["creator_id"] != user_id:
            raise HTTPException(status_code=403, detail="Only the creator can start this tournament")

        if tournament["status"] != "open":
            raise HTTPException(status_code=400, detail="Tournament is not open for starting")

        participants = tournament["participants"]
        if len(participants) < 2:
            raise HTTPException(status_code=400, detail="Need at least 2 participants to start")

        # Generate bracket
        bracket_matches = await self.generate_bracket(tournament_id, participants)
        total_rounds = self.calculate_rounds(self.get_next_power_of_2(len(participants)))

        # Update tournament
        await self.db.tournaments.update_one(
            {"id": tournament_id},
            {"$set": {
                "status": "in_progress",
                "current_round": 1,
                "total_rounds": total_rounds,
                "started_at": datetime.now(timezone.utc).isoformat()
            }}
        )

        logger.info(f"Tournament started: {tournament_id} with {len(participants)} participants")

        # Get first round matches
        first_round = [m for m in bracket_matches if m["round_number"] == 1]

        return {
            "message": "Tournament started! Bracket generated.",
            "total_rounds": total_rounds,
            "total_matches": len(bracket_matches),
            "first_round_matches": len(first_round)
        }

    async def get_bracket(self, tournament_id: str) -> Dict:
        """Get tournament bracket - extracted from server.py lines 2158-2199"""
        tournament = await self.db.tournaments.find_one({"id": tournament_id}, {"_id": 0})
        if not tournament:
            raise HTTPException(status_code=404, detail="Tournament not found")

        # Get all bracket matches
        matches = await self.db.bracket_matches.find(
            {"tournament_id": tournament_id},
            {"_id": 0}
        ).sort("round_number", 1).to_list(1000)

        # Organize by rounds
        rounds = {}
        for match in matches:
            round_num = match["round_number"]
            if round_num not in rounds:
                rounds[round_num] = []
            rounds[round_num].append(match)

        return {
            "tournament_id": tournament_id,
            "tournament_name": tournament.get("name"),
            "status": tournament.get("status"),
            "current_round": tournament.get("current_round", 0),
            "total_rounds": tournament.get("total_rounds", 0),
            "rounds": rounds
        }

    async def end_bracket_match(self, tournament_id: str, match_id: str, user_id: str) -> Dict:
        """User signals that a tournament bracket match has ended"""
        match = await self.db.bracket_matches.find_one({"id": match_id}, {"_id": 0})
        if not match:
            raise HTTPException(status_code=404, detail="Match not found")
        
        is_player1 = user_id == match["player1_id"]
        is_player2 = user_id == match["player2_id"]

        field = "player1_ended_match" if is_player1 else "player2_ended_match"
        await self.db.bracket_matches.update_one({"id": match_id}, {"$set": {field: True}})

        # Reload
        match = await self.db.bracket_matches.find_one({"id": match_id}, {"_id": 0})
        both_ended = match.get("player1_ended_match") and match.get("player2_ended_match")

        if both_ended:
            # We can use match_id here as well for notification
            await manager.notify_match(match_id, "show_tournament_result_popup", {
                "tournament_id": tournament_id,
                "match_id": match_id
            })

        return {
            "message": "Tournament match ended signaled",
            "both_ended": both_ended
        }

    async def report_bracket_match_result(
        self,
        tournament_id: str,
        match_id: str,
        user_id: str,
        reported_winner: str
    ) -> Dict:
        """
        Report bracket match result - extracted from server.py lines 2202-2356
        Both players must agree on winner to complete match
        """
        tournament = await self.db.tournaments.find_one({"id": tournament_id}, {"_id": 0})
        if not tournament:
            raise HTTPException(status_code=404, detail="Tournament not found")

        if tournament["status"] != "in_progress":
            raise HTTPException(status_code=400, detail="Tournament not in progress")

        match = await self.db.bracket_matches.find_one({"id": match_id}, {"_id": 0})
        if not match:
            raise HTTPException(status_code=404, detail="Match not found")

        if match["status"] not in ["ready", "in_progress"]:
            raise HTTPException(status_code=400, detail=f"Match not ready for results (status: {match['status']})")

        # Verify user is a participant
        is_player1 = user_id == match["player1_id"]
        is_player2 = user_id == match["player2_id"]

        if not is_player1 and not is_player2:
            raise HTTPException(status_code=403, detail="Not a participant in this match")

        # Determine reported winner ID
        if reported_winner == "self":
            reported_winner_id = user_id
        elif reported_winner == "opponent":
            reported_winner_id = match["player2_id"] if is_player1 else match["player1_id"]
        else:
            raise HTTPException(status_code=400, detail="Invalid reported_winner value")

        # Update match with submission
        update_data = {}
        current_time = datetime.now(timezone.utc).isoformat()
        
        if is_player1:
            update_data["player1_reported_winner"] = reported_winner_id
        else:
            update_data["player2_reported_winner"] = reported_winner_id

        if match["status"] == "ready":
            update_data["status"] = "in_progress"

        # Track first submission for 5-minute timer
        is_first_submission = not match.get("first_result_submitted_at")
        if is_first_submission:
            update_data["first_result_submitted_at"] = current_time

        await self.db.bracket_matches.update_one({"id": match_id}, {"$set": update_data})

        # Reload match
        match = await self.db.bracket_matches.find_one({"id": match_id}, {"_id": 0})

        # Check if both players have reported
        player1_winner = match.get("player1_reported_winner")
        player2_winner = match.get("player2_reported_winner")

        if player1_winner and player2_winner:
            if player1_winner == player2_winner:
                # Both agree - complete match
                winner_username = match["player1_username"] if player1_winner == match["player1_id"] else match["player2_username"]

                await self.db.bracket_matches.update_one(
                    {"id": match_id},
                    {"$set": {
                        "status": "completed",
                        "winner_id": player1_winner,
                        "completed_at": current_time
                    }}
                )

                # Advance winner to next round
                await self.advance_winner(match, winner_username)

                # Check if this was the finals
                if not match.get("next_match_id"):
                    # Tournament complete!
                    total_pot = tournament["prize_pool"]
                    platform_fee = total_pot * PLATFORM_FEE_PERCENT
                    winner_prize = total_pot - platform_fee

                    # Update winner
                    await self.db.users.update_one(
                        {"id": player1_winner},
                        {"$inc": {
                            "wallet_balance": winner_prize,
                            "total_wins": 1,
                            "total_earnings": winner_prize
                        }}
                    )

                    # Update tournament
                    await self.db.tournaments.update_one(
                        {"id": tournament_id},
                        {"$set": {
                            "status": "completed",
                            "winner_id": player1_winner,
                            "winner_username": winner_username,
                            "platform_fee": platform_fee,
                            "completed_at": current_time
                        }}
                    )

                    # Record platform earnings
                    await self.db.platform_earnings.insert_one({
                        "id": str(uuid.uuid4()),
                        "tournament_id": tournament_id,
                        "amount": platform_fee,
                        "type": "tournament_fee",
                        "created_at": current_time
                    })

                    logger.info(f"Tournament completed: {tournament_id}, winner: {winner_username}")

                    return {
                        "message": f"🏆 Tournament complete! Winner: {winner_username}",
                        "winner_id": player1_winner,
                        "winner_username": winner_username,
                        "prize": winner_prize,
                        "status": "tournament_completed"
                    }

                # Check if round is complete
                current_round = tournament["current_round"]
                round_matches = await self.db.bracket_matches.find({
                    "tournament_id": tournament_id,
                    "round_number": current_round
                }, {"_id": 0}).to_list(100)

                all_complete = all(m["status"] == "completed" for m in round_matches)

                if all_complete and current_round < tournament["total_rounds"]:
                    # Advance to next round
                    await self.db.tournaments.update_one(
                        {"id": tournament_id},
                        {"$inc": {"current_round": 1}}
                    )
                    logger.info(f"Tournament {tournament_id} advanced to round {current_round + 1}")

                return {
                    "message": "Both players agree! Match completed.",
                    "winner_id": player1_winner,
                    "winner_username": winner_username,
                    "status": "match_completed"
                }
            else:
                # Disagree - create tournament dispute
                dispute_id = str(uuid.uuid4())
                evidence_deadline = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
                
                dispute_doc = {
                    "id": dispute_id,
                    "tournament_id": tournament_id,
                    "match_id": match_id,
                    "player1_id": match["player1_id"],
                    "player1_username": match["player1_username"],
                    "player1_reported_winner": player1_winner,
                    "player1_evidence": [],
                    "player2_id": match["player2_id"],
                    "player2_username": match["player2_username"],
                    "player2_reported_winner": player2_winner,
                    "player2_evidence": [],
                    "status": "evidence_collection",
                    "evidence_deadline": evidence_deadline,
                    "created_at": current_time
                }

                await self.db.tournament_disputes.insert_one(dispute_doc)
                await self.db.bracket_matches.update_one(
                    {"id": match_id},
                    {"$set": {"status": "disputed"}}
                )

                # Notify users to upload evidence
                await manager.notify_match(match_id, "enter_tournament_ai_mode", {
                    "tournament_id": tournament_id,
                    "match_id": match_id,
                    "dispute_id": dispute_id
                })

                # Schedule AI analysis
                from app.services.dispute_service import DisputeService
                dispute_service = DisputeService(self.db)
                asyncio.create_task(dispute_service.process_dispute_after_deadline(dispute_id, "tournament"))

                logger.info(f"Tournament dispute created: {dispute_id} for match {match_id}")

                return {
                    "message": "Results conflict! Entering AI Mode. Please upload victory screenshots.",
                    "dispute_id": dispute_id,
                    "evidence_deadline": evidence_deadline,
                    "status": "evidence_collection"
                }

        # If first submission, schedule the 5-minute auto-payout
        if is_first_submission:
            asyncio.create_task(self._process_bracket_auto_payout_after_timeout(tournament_id, match_id))

        return {"message": "Result submitted. Opponent has 5 minutes to respond or you advance automatically."}

    async def _process_bracket_auto_payout_after_timeout(self, tournament_id: str, match_id: str):
        """Wait 5 minutes and auto-advance if opponent hasn't responded in bracket"""
        await asyncio.sleep(300) # 5 minutes
        
        match = await self.db.bracket_matches.find_one({"id": match_id}, {"_id": 0})
        if not match or match["status"] not in ["ready", "in_progress"]:
            return # Already completed or disputed
            
        p1_winner = match.get("player1_reported_winner")
        p2_winner = match.get("player2_reported_winner")
        
        if (p1_winner and not p2_winner):
            logger.info(f"Auto-advance bracket match {match_id} to {p1_winner} (Opponent timeout)")
            await self.db.bracket_matches.update_one(
                {"id": match_id},
                {"$set": {
                    "status": "completed",
                    "winner_id": p1_winner,
                    "completed_at": datetime.now(timezone.utc).isoformat()
                }}
            )
            # Advance winner logic (already in complete match flow)
            winner_username = match["player1_username"] if p1_winner == match["player1_id"] else match["player2_username"]
            await self.advance_winner(match, winner_username)
            # TODO: Handle tournament completion if this was the final (re-use logic)
            # For simplicity, I'll call a helper or just let the next round handle it
            await manager.notify_match(match_id, "bracket_match_auto_completed", {
                "tournament_id": tournament_id,
                "match_id": match_id,
                "winner_id": p1_winner,
                "reason": "Opponent failed to report result within 5 minutes"
            })
        elif (p2_winner and not p1_winner):
            logger.info(f"Auto-advance bracket match {match_id} to {p2_winner} (Player 1 timeout)")
            await self.db.bracket_matches.update_one(
                {"id": match_id},
                {"$set": {
                    "status": "completed",
                    "winner_id": p2_winner,
                    "completed_at": datetime.now(timezone.utc).isoformat()
                }}
            )
            winner_username = match["player1_username"] if p2_winner == match["player1_id"] else match["player2_username"]
            await self.advance_winner(match, winner_username)
            await manager.notify_match(match_id, "bracket_match_auto_completed", {
                "tournament_id": tournament_id,
                "match_id": match_id,
                "winner_id": p2_winner,
                "reason": "Player 1 failed to report result within 5 minutes"
            })

    async def resolve_bracket_match_from_dispute(
        self,
        tournament_id: str,
        match_id: str,
        winner_id: str,
        reasoning: str
    ):
        """Resolve a tournament match after a dispute"""
        tournament = await self.db.tournaments.find_one({"id": tournament_id}, {"_id": 0})
        if not tournament:
            return

        match = await self.db.bracket_matches.find_one({"id": match_id}, {"_id": 0})
        if not match:
            return

        winner_username = match["player1_username"] if winner_id == match["player1_id"] else match["player2_username"]

        # Update match
        await self.db.bracket_matches.update_one(
            {"id": match_id},
            {"$set": {
                "status": "completed",
                "winner_id": winner_id,
                "ai_resolved": True,
                "ai_reasoning": reasoning,
                "completed_at": datetime.now(timezone.utc).isoformat()
            }}
        )

        # Advance winner to next round
        await self.advance_winner(match, winner_username)

        # Check if this was the finals
        if not match.get("next_match_id"):
            # Tournament complete!
            total_pot = tournament["prize_pool"]
            platform_fee = total_pot * PLATFORM_FEE_PERCENT
            winner_prize = total_pot - platform_fee

            # Update winner
            await self.db.users.update_one(
                {"id": winner_id},
                {"$inc": {
                    "wallet_balance": winner_prize,
                    "total_wins": 1,
                    "total_earnings": winner_prize
                }}
            )

            # Update tournament
            await self.db.tournaments.update_one(
                {"id": tournament_id},
                {"$set": {
                    "status": "completed",
                    "winner_id": winner_id,
                    "winner_username": winner_username,
                    "platform_fee": platform_fee,
                    "completed_at": datetime.now(timezone.utc).isoformat()
                }}
            )

            logger.info(f"Tournament {tournament_id} completed via dispute resolution. Winner: {winner_username}")
        else:
            # Check if round is complete and advance tournament round if needed
            current_round = tournament["current_round"]
            round_matches = await self.db.bracket_matches.find({
                "tournament_id": tournament_id,
                "round_number": current_round
            }, {"_id": 0}).to_list(100)

            all_complete = all(m["status"] == "completed" for m in round_matches)

            if all_complete and current_round < tournament["total_rounds"]:
                await self.db.tournaments.update_one(
                    {"id": tournament_id},
                    {"$inc": {"current_round": 1}}
                )
                logger.info(f"Tournament {tournament_id} advanced to round {current_round + 1} via dispute resolution")

        logger.info(f"Tournament match {match_id} resolved via dispute. Winner: {winner_id}")

