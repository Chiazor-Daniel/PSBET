"""
Dispute Service
Handles dispute creation, evidence submission, and AI analysis
Extracted from server.py
"""
import uuid
import asyncio
import base64
import json
import logging
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Optional
from pathlib import Path
from fastapi import HTTPException, UploadFile, Form, File
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.config import settings
from app.core.utils import transform_document, transform_documents
from app.integrations.llm_integration import LlmChat, UserMessage, ImageContent
from app.models.dispute import DisputeCreate, DisputeResponse
from app.services.file_service import FileService

logger = logging.getLogger(__name__)

# Constants
DISPUTE_EVIDENCE_WINDOW_HOURS = 1
PLATFORM_FEE_PERCENT = 0.10


class DisputeService:
    """Service for dispute operations"""
    
    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
    
    async def create_dispute(
        self,
        dispute_data: DisputeCreate,
        user_id: str,
        username: str
    ) -> DisputeResponse:
        """Create a dispute - extracted from server.py lines 2517-2567"""
        match = await self.db.matches.find_one({"id": dispute_data.match_id}, {"_id": 0})
        if not match:
            raise HTTPException(status_code=404, detail="Match not found")
        if user_id not in [match["creator_id"], match.get("opponent_id")]:
            raise HTTPException(status_code=403, detail="Not a participant")
        
        # Check if dispute already exists
        existing = await self.db.disputes.find_one({"match_id": dispute_data.match_id})
        if existing:
            raise HTTPException(status_code=400, detail="Dispute already exists for this match")
        
        dispute_id = str(uuid.uuid4())
        evidence_deadline = (datetime.now(timezone.utc) + timedelta(hours=DISPUTE_EVIDENCE_WINDOW_HOURS)).isoformat()
        
        dispute_doc = {
            "id": dispute_id,
            "match_id": dispute_data.match_id,
            "reporter_id": user_id,
            "reporter_username": username,
            "reason": dispute_data.reason,
            "evidence": dispute_data.evidence,
            "status": "evidence_collection",
            "resolution": None,
            "admin_notes": None,
            "evidence_deadline": evidence_deadline,
            "player1_id": match["creator_id"],
            "player1_username": match["creator_username"],
            "player1_evidence": [],
            "player2_id": match["opponent_id"],
            "player2_username": match["opponent_username"],
            "player2_evidence": [],
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        await self.db.disputes.insert_one(dispute_doc)
        await self.db.matches.update_one({"id": dispute_data.match_id}, {"$set": {"status": "disputed"}})
        
        # Schedule AI analysis after evidence window
        asyncio.create_task(self.process_dispute_after_deadline(dispute_id, "match"))

        logger.info(f"Dispute created: {dispute_id} for match {dispute_data.match_id}")

        # Transform and return
        dispute_doc = transform_document(dispute_doc)
        return DisputeResponse(**dispute_doc)
    
    async def get_disputes(self, user_id: str) -> List[DisputeResponse]:
        """Get user's disputes - extracted from server.py lines 2569-2572"""
        disputes = await self.db.disputes.find(
            {"reporter_id": user_id}
        ).sort("created_at", -1).to_list(100)
        # Transform all disputes
        disputes = transform_documents(disputes)
        return [DisputeResponse(**d) for d in disputes]
    
    async def get_dispute(self, dispute_id: str) -> DisputeResponse:
        """Get a single dispute - extracted from server.py lines 2574-2589"""
        dispute = await self.db.disputes.find_one({"id": dispute_id})
        if not dispute:
            raise HTTPException(status_code=404, detail="Dispute not found")
        # Transform dispute
        dispute = transform_document(dispute)
        return DisputeResponse(**dispute)
    
    async def get_dispute_for_match(self, match_id: str) -> Optional[Dict]:
        """Get dispute for a match - extracted from server.py lines 2781-2792"""
        dispute = await self.db.disputes.find_one({"match_id": match_id})
        # Transform dispute if exists
        return transform_document(dispute) if dispute else None
    
    async def submit_evidence(
        self,
        dispute_id: str,
        user_id: str,
        description: Optional[str] = None,
        file: Optional[UploadFile] = None,
        dispute_type: str = "match"
    ) -> Dict:
        """Submit evidence for dispute - extracted from server.py lines 2592-2663"""
        collection = self.db.disputes if dispute_type == "match" else self.db.tournament_disputes
        dispute = await collection.find_one({"id": dispute_id}, {"_id": 0})
        
        if not dispute:
            raise HTTPException(status_code=404, detail="Dispute not found")
        
        if dispute["status"] != "evidence_collection":
            raise HTTPException(status_code=400, detail="Evidence collection period has ended")
        
        # Check deadline
        deadline_str = dispute.get("evidence_deadline")
        if deadline_str:
            deadline = datetime.fromisoformat(deadline_str.replace('Z', '+00:00'))
            if datetime.now(timezone.utc) > deadline:
                raise HTTPException(status_code=400, detail="Evidence submission deadline has passed")
        
        # Verify user is a participant
        if user_id not in [dispute["player1_id"], dispute["player2_id"]]:
            raise HTTPException(status_code=403, detail="Not a participant in this dispute")
        
        is_player1 = user_id == dispute["player1_id"]
        
        image_url = None
        
        # Handle file upload
        if file and file.filename:
            image_url, _ = await FileService.upload_image(file)
        
        # Create evidence entry
        evidence_entry = {
            "id": str(uuid.uuid4()),
            "description": description or "",
            "image_url": image_url,
            "submitted_at": datetime.now(timezone.utc).isoformat()
        }
        
        # Add to appropriate player's evidence
        field = "player1_evidence" if is_player1 else "player2_evidence"
        await collection.update_one(
            {"id": dispute_id},
            {"$push": {field: evidence_entry}}
        )
        
        logger.info(f"Evidence submitted for {dispute_type} dispute {dispute_id} by {'player1' if is_player1 else 'player2'}")

        return {"message": "Evidence submitted successfully", "evidence_id": evidence_entry["id"]}

    async def analyze_dispute_with_ai(
        self,
        dispute_id: str,
        game_name: str,
        player1_username: str,
        player1_evidence: List[dict],
        player2_username: str,
        player2_evidence: List[dict]
    ) -> dict:
        """
        Use Gemini to analyze game screenshots
        Returns: {decision: 'player1'|'player2'|'inconclusive', confidence: float, reasoning: str}
        """
        if not settings.GEMINI_API_KEY:
            logger.warning("GEMINI_API_KEY not configured - AI analysis unavailable")
            return {
                "decision": "inconclusive",
                "confidence": 0,
                "reasoning": "AI analysis not available - requires manual review"
            }

        try:
            # Initialize LLM Chat with vision capabilities
            llm = LlmChat(
                session_id=f"dispute_{dispute_id}",
                system_message="You are an expert gaming dispute resolver for PSBET. Analyze game screenshots to determine match winners."
            )

            # Collect all images
            player1_images = []
            for evidence in player1_evidence:
                if evidence.get('image_url'):
                    image_path = settings.upload_dir / evidence['image_url'].split('/')[-1]
                    if image_path.exists():
                        with open(image_path, 'rb') as f:
                            image_data = base64.b64encode(f.read()).decode('utf-8')
                            player1_images.append(image_data)

            player2_images = []
            for evidence in player2_evidence:
                if evidence.get('image_url'):
                    image_path = settings.upload_dir / evidence['image_url'].split('/')[-1]
                    if image_path.exists():
                        with open(image_path, 'rb') as f:
                            image_data = base64.b64encode(f.read()).decode('utf-8')
                            player2_images.append(image_data)

            # Run Gemini analysis
            return await llm.analyze_dispute(
                game_name=game_name,
                player1_username=player1_username,
                player1_images=player1_images,
                player2_username=player2_username,
                player2_images=player2_images
            )

        except Exception as e:
            logger.error(f"AI dispute analysis error: {e}")
            return {
                "decision": "inconclusive",
                "confidence": 0,
                "reasoning": f"AI analysis error: {str(e)}"
            }

    async def process_dispute_after_deadline(self, dispute_id: str, dispute_type: str = "match"):
        """Background task to process dispute after evidence deadline - extracted from server.py lines 1141-1273"""
        await asyncio.sleep(DISPUTE_EVIDENCE_WINDOW_HOURS * 3600)  # Wait 1 hour

        collection = self.db.disputes if dispute_type == "match" else self.db.tournament_disputes
        dispute = await collection.find_one({"id": dispute_id}, {"_id": 0})

        if not dispute or dispute.get("status") != "evidence_collection":
            return  # Already resolved or doesn't exist

        # Get match/game info
        if dispute_type == "match":
            match = await self.db.matches.find_one({"id": dispute["match_id"]}, {"_id": 0})
            game_name = match.get("game_name", "Unknown Game") if match else "Unknown Game"
        else:
            tournament = await self.db.tournaments.find_one({"id": dispute["tournament_id"]}, {"_id": 0})
            game_name = tournament.get("game_name", "Unknown Game") if tournament else "Unknown Game"

        # Get evidence from both players
        player1_evidence = dispute.get("player1_evidence", [])
        player2_evidence = dispute.get("player2_evidence", [])

        # Run AI analysis
        ai_result = await self.analyze_dispute_with_ai(
            dispute_id=dispute_id,
            game_name=game_name,
            player1_username=dispute.get("player1_username", "Player 1"),
            player1_evidence=player1_evidence,
            player2_username=dispute.get("player2_username", "Player 2"),
            player2_evidence=player2_evidence
        )

        # Update dispute with AI decision
        if ai_result["decision"] != "inconclusive" and ai_result["confidence"] >= 0.7:
            # AI is confident - auto-resolve
            winner_id = dispute["player1_id"] if ai_result["decision"] == "player1" else dispute["player2_id"]

            await collection.update_one(
                {"id": dispute_id},
                {"$set": {
                    "status": "resolved_by_ai",
                    "ai_decision": ai_result["decision"],
                    "ai_confidence": ai_result["confidence"],
                    "ai_reasoning": ai_result["reasoning"],
                    "winner_id": winner_id,
                    "resolved_at": datetime.now(timezone.utc).isoformat()
                }}
            )

            # Complete the match with AI decision
            if dispute_type == "match":
                from app.services.match_service import MatchService
                match_service = MatchService(self.db)
                await match_service.complete_match_from_dispute(
                    dispute["match_id"],
                    winner_id,
                    f"AI Decision: {ai_result['reasoning']}"
                )
            else:
                # Tournament dispute
                from app.services.tournament_service import TournamentService
                tournament_service = TournamentService(self.db)
                
                # We need a method to resolve tournament match from dispute
                await tournament_service.resolve_bracket_match_from_dispute(
                    dispute["tournament_id"],
                    dispute["match_id"],
                    winner_id,
                    f"AI Decision: {ai_result['reasoning']}"
                )

            logger.info(f"Dispute {dispute_id} resolved by AI: {ai_result['decision']}")
        else:
            # AI inconclusive - escalate to admin
            await collection.update_one(
                {"id": dispute_id},
                {"$set": {
                    "status": "pending_admin",
                    "ai_decision": ai_result["decision"],
                    "ai_confidence": ai_result["confidence"],
                    "ai_reasoning": ai_result["reasoning"],
                    "escalated_at": datetime.now(timezone.utc).isoformat()
                }}
            )

            logger.info(f"Dispute {dispute_id} escalated to admin - AI inconclusive")

    async def trigger_ai_analysis(self, dispute_id: str) -> Dict:
        """Admin triggers AI analysis immediately - extracted from server.py lines 2666-2779"""
        dispute = await self.db.disputes.find_one({"id": dispute_id}, {"_id": 0})
        if not dispute:
            raise HTTPException(status_code=404, detail="Dispute not found")

        if dispute["status"] not in ["evidence_collection", "pending", "pending_admin"]:
            raise HTTPException(status_code=400, detail=f"Cannot analyze dispute in status: {dispute['status']}")

        # Get match info
        match = await self.db.matches.find_one({"id": dispute["match_id"]}, {"_id": 0})
        game_name = match.get("game_name", "Unknown Game") if match else "Unknown Game"

        # Run AI analysis
        ai_result = await self.analyze_dispute_with_ai(
            dispute_id=dispute_id,
            game_name=game_name,
            player1_username=dispute.get("player1_username", "Player 1"),
            player1_evidence=dispute.get("player1_evidence", []),
            player2_username=dispute.get("player2_username", "Player 2"),
            player2_evidence=dispute.get("player2_evidence", [])
        )

        # Update dispute with AI result
        if ai_result["decision"] != "inconclusive" and ai_result["confidence"] >= 0.7:
            winner_id = dispute["player1_id"] if ai_result["decision"] == "player1" else dispute["player2_id"]

            await self.db.disputes.update_one(
                {"id": dispute_id},
                {"$set": {
                    "status": "resolved_by_ai",
                    "ai_decision": ai_result["decision"],
                    "ai_confidence": ai_result["confidence"],
                    "ai_reasoning": ai_result["reasoning"],
                    "winner_id": winner_id,
                    "resolved_at": datetime.now(timezone.utc).isoformat()
                }}
            )

            # Complete the match
            from app.services.match_service import MatchService
            match_service = MatchService(self.db)
            await match_service.complete_match_from_dispute(
                dispute["match_id"],
                winner_id,
                f"AI Decision: {ai_result['reasoning']}"
            )

            return {
                "message": "AI resolved the dispute",
                "decision": ai_result["decision"],
                "confidence": ai_result["confidence"],
                "reasoning": ai_result["reasoning"],
                "winner_id": winner_id
            }
        else:
            await self.db.disputes.update_one(
                {"id": dispute_id},
                {"$set": {
                    "status": "pending_admin",
                    "ai_decision": ai_result["decision"],
                    "ai_confidence": ai_result["confidence"],
                    "ai_reasoning": ai_result["reasoning"],
                    "escalated_at": datetime.now(timezone.utc).isoformat()
                }}
            )

            return {
                "message": "AI could not resolve - escalated to admin",
                "decision": ai_result["decision"],
                "confidence": ai_result["confidence"],
                "reasoning": ai_result["reasoning"]
            }

