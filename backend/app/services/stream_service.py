"""
Stream Service
Handles live stream monitoring and AI spectator analysis
"""
import asyncio
import logging
import base64
import io
import cv2
import numpy as np
import streamlink
from datetime import datetime, timezone
from typing import Dict, Optional, List
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.config import settings
from app.integrations.llm_integration import LlmChat
from app.websocket.manager import manager

logger = logging.getLogger(__name__)


class StreamService:
    """Service for monitoring live streams and automatic win allocation"""
    
    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.monitoring_tasks = {}  # match_id -> task
        self.latest_frames = {}    # match_id -> base64_frame
    
    async def start_monitoring(self, match_id: str):
        """Start monitoring a match's stream"""
        if match_id in self.monitoring_tasks:
            return
        
        task = asyncio.create_task(self._monitor_match_stream(match_id))
        self.monitoring_tasks[match_id] = task
        logger.info(f"Started AI spectator for match {match_id}")
    
    async def stop_monitoring(self, match_id: str):
        """Stop monitoring a match's stream"""
        if match_id in self.monitoring_tasks:
            self.monitoring_tasks[match_id].cancel()
            del self.monitoring_tasks[match_id]
            if match_id in self.latest_frames:
                del self.latest_frames[match_id]
            logger.info(f"Stopped AI spectator for match {match_id}")

    async def get_latest_frame(self, match_id: str) -> Optional[str]:
        """Get the latest captured frame for a match"""
        return self.latest_frames.get(match_id)

    async def _monitor_match_stream(self, match_id: str):
        """Internal loop to monitor a match stream"""
        try:
            while True:
                match = await self.db.matches.find_one({"id": match_id})
                if not match or match["status"] != "in_progress":
                    break
                
                stream_url = match.get("stream_url")
                if not stream_url:
                    await asyncio.sleep(60)
                    continue
                
                # 1. Capture real frame using streamlink + opencv
                frame_base64 = await self._capture_frame(stream_url)
                
                if frame_base64:
                    self.latest_frames[match_id] = frame_base64
                    
                    # 2. Analyze frame with Gemini
                    llm = LlmChat(
                        session_id=f"spectator_{match_id}",
                        system_message="You are an AI spectator for PSBET. Monitor live streams to detect match outcomes."
                    )
                    
                    result = await llm.analyze_stream_frame(
                        game_name=match["game_name"],
                        frame_base64=frame_base64,
                        player1_username=match["creator_username"],
                        player2_username=match.get("opponent_username", "Unknown")
                    )
                    
                    logger.info(f"AI Spectator Result for {match_id}: {result}")
                    
                    # 3. Auto-resolve if match ended with high confidence
                    if result.get("match_ended") and result.get("confidence", 0) >= 0.9:
                        winner_username = result.get("winner")
                        winner_id = None
                        
                        if winner_username == "player1":
                            winner_id = match["creator_id"]
                        elif winner_username == "player2":
                            winner_id = match["opponent_id"]
                        
                        if winner_id:
                            await self._auto_resolve_match(match_id, winner_id, result.get("reasoning", "AI detection"))
                            break 
                
                # Check every 15 seconds for more "real-time" feel
                await asyncio.sleep(15)
                
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error(f"Error in stream monitoring for match {match_id}: {e}")
        finally:
            if match_id in self.monitoring_tasks:
                del self.monitoring_tasks[match_id]

    async def _capture_frame(self, stream_url: str) -> Optional[str]:
        """Capture a frame from a live stream URL"""
        try:
            # Run blocking streamlink/cv2 operations in a thread
            return await asyncio.to_thread(self._sync_capture_frame, stream_url)
        except Exception as e:
            logger.error(f"Frame capture failed: {e}")
            return None

    def _sync_capture_frame(self, stream_url: str) -> Optional[str]:
        """Synchronous part of frame capture"""
        try:
            # Get stream URL via streamlink
            streams = streamlink.streams(stream_url)
            if not streams:
                return None
            
            # Prefer 'worst' quality to save bandwidth/processing
            stream = streams.get('worst') or streams.get('360p') or list(streams.values())[0]
            
            cap = cv2.VideoCapture(stream.url)
            success, frame = cap.read()
            cap.release()
            
            if success:
                # Resize to standard size to save tokens/bandwidth
                frame = cv2.resize(frame, (640, 360))
                _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
                return base64.b64encode(buffer).decode('utf-8')
            
            return None
        except Exception as e:
            logger.error(f"Sync frame capture error: {e}")
            return None

    async def _auto_resolve_match(self, match_id: str, winner_id: str, reasoning: str):
        """Automatically resolve a match based on AI analysis"""
        logger.info(f"Auto-resolving match {match_id} with winner {winner_id}. Reasoning: {reasoning}")
        
        match = await self.db.matches.find_one({"id": match_id})
        if not match or match["status"] != "in_progress":
            return

        # Calculate winnings
        total_pool = match["bet_amount"] * 2
        fee = total_pool * settings.PLATFORM_FEE_PERCENT
        winnings = total_pool - fee
        
        # Update match status
        await self.db.matches.update_one(
            {"id": match_id},
            {"$set": {
                "status": "completed",
                "winner_id": winner_id,
                "ai_resolved": True,
                "ai_reasoning": reasoning,
                "platform_fee": fee,
                "completed_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        # Add funds to winner
        await self.db.users.update_one(
            {"id": winner_id},
            {"$inc": {"wallet_balance": winnings}}
        )
        
        # Notify users
        await manager.notify_match(match_id, "match_completed", {
            "match_id": match_id,
            "winner_id": winner_id,
            "reason": "AI Spectator detected match end",
            "reasoning": reasoning
        })
        
        logger.info(f"Match {match_id} auto-resolved by AI spectator")


# Singleton instance
_stream_service = None

def get_stream_service(db: AsyncIOMotorDatabase) -> StreamService:
    """Get the singleton StreamService instance"""
    global _stream_service
    if _stream_service is None:
        _stream_service = StreamService(db)
    return _stream_service
