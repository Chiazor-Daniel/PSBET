"""
LLM Integration for AI-Powered Match Analysis
Uses Google Gemini (Free Tier) with vision capabilities
"""
import base64
import json
import logging
import io
import os
from typing import List, Dict, Optional
from pydantic import BaseModel
from google import genai
from PIL import Image

from app.core.config import settings

logger = logging.getLogger(__name__)


class ImageContent(BaseModel):
    """Image content for vision analysis"""
    image_base64: str
    detail: str = "high"


class UserMessage(BaseModel):
    """User message with optional image attachments"""
    text: str
    file_contents: List[ImageContent] = []


class LlmChat:
    """
    LLM Chat integration with vision capabilities
    Uses Gemini 1.5 Flash for high-speed, low-cost analysis
    """
    
    def __init__(
        self, 
        api_key: Optional[str] = None,
        session_id: str = "default",
        system_message: str = ""
    ):
        """
        Initialize LLM Chat
        
        Args:
            api_key: Google Gemini API key
            session_id: Unique session identifier
            system_message: System prompt for the conversation
        """
        self.api_key = api_key or settings.GEMINI_API_KEY
        self.session_id = session_id
        self.system_message = system_message
        self.model_name = "gemini-2.0-flash" # Use stable flash or flash-preview
        
        if self.api_key:
            # New GenAI Client
            self.client = genai.Client(api_key=self.api_key)
            self.config = {
                "system_instruction": system_message,
                "response_mime_type": "application/json"
            }
        else:
            logger.warning("GEMINI_API_KEY not configured")
            self.client = None

    async def analyze_dispute(
        self,
        game_name: str,
        player1_username: str,
        player1_images: List[str],
        player2_username: str,
        player2_images: List[str]
    ) -> Dict:
        """Analyze a dispute using vision capabilities"""
        if not self.client:
            return {
                "decision": "inconclusive",
                "confidence": 0,
                "reasoning": "AI analysis unavailable (Missing API Key)",
                "scores_detected": "N/A"
            }

        prompt = f"""DISPUTE DETAILS:
- Game: {game_name}
- Player 1: {player1_username}
- Player 2: {player2_username}

YOUR TASK:
Analyze the evidence screenshots from both players to determine who won the match.

WHAT TO LOOK FOR:
1. Final game scores (e.g. 3-2, 105-100).
2. Victory/Winner/Winner's Circle screens.
3. If it's FIFA/FC, look for the team names or logos and match them to the players if possible.
4. Check for "Match Summary" or "Match Results" headings.
5. Identify which player is which based on usernames if they appear on screen.

IMPORTANT RULES:
- Only decide if you have CLEAR evidence.
- If evidence is missing, blurry, or conflicting, mark as "inconclusive".
- Be 100% certain before declaring a winner.

RESPOND IN THIS EXACT JSON FORMAT:
{{
    "decision": "player1" | "player2" | "inconclusive",
    "confidence": 0.0 to 1.0,
    "reasoning": "Explain exactly what you saw (e.g. 'Player 1\'s team won 3-1 as seen in the match summary')",
    "scores_detected": "e.g. '3-1'"
}}"""

        try:
            # Prepare contents with text and images
            contents = [prompt]
            
            # Add Player 1 evidence
            for i, img_b64 in enumerate(player1_images):
                contents.append({
                    "mime_type": "image/jpeg",
                    "data": img_b64
                })
            
            # Add Player 2 evidence
            for i, img_b64 in enumerate(player2_images):
                contents.append({
                    "mime_type": "image/jpeg",
                    "data": img_b64
                })

            # Call Gemini
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=contents,
                config=self.config
            )
            
            # Parse response
            result = json.loads(response.text)
            logger.info(f"AI Dispute Analysis complete for match {game_name}: {result['decision']}")
            return result
        except Exception as e:
            logger.error(f"Gemini API error: {e}")
            return {
                "decision": "inconclusive",
                "confidence": 0,
                "reasoning": f"AI Error: {str(e)}",
                "scores_detected": "N/A"
            }

    async def analyze_stream_frame(
        self,
        game_name: str,
        frame_base64: str,
        player1_username: str,
        player2_username: str
    ) -> Dict:
        """Analyze a single frame from a live stream"""
        if not self.client:
            return {
                "match_ended": False,
                "winner": "unknown",
                "confidence": 0,
                "reasoning": "AI Spectator disabled"
            }

        prompt = f"""AI SPECTATOR MODE:
- Game: {game_name}
- Player 1: {player1_username} (Creator)
- Player 2: {player2_username} (Opponent)

Analyze this frame from a live stream. 

YOUR TASK:
1. Detect if the match has officially ended (e.g. final whistle in FIFA, end of game screen).
2. Identify the winner based on scores, victory text, or game-over graphics.
3. If it's FIFA/FC, try to correlate team names with the players.

RESPOND IN THIS EXACT JSON FORMAT:
{{
    "match_ended": true | false,
    "winner": "player1" | "player2" | "unknown",
    "confidence": 0.0 to 1.0,
    "detected_scores": "e.g. 3-1",
    "reasoning": "What visual cues did you see?"
}}"""

        try:
            contents = [
                prompt,
                {
                    "mime_type": "image/jpeg",
                    "data": frame_base64
                }
            ]

            response = self.client.models.generate_content(
                model=self.model_name,
                contents=contents,
                config=self.config
            )
            
            result = json.loads(response.text)
            return result
        except Exception as e:
            logger.error(f"Gemini Spectator error: {e}")
            return {
                "match_ended": False,
                "winner": "unknown",
                "confidence": 0,
                "reasoning": f"AI Error: {str(e)}"
            }
