"""
WebSocket Routes
Extracted from server.py
"""
import logging
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.websocket.manager import manager

logger = logging.getLogger(__name__)

router = APIRouter(tags=["WebSocket"])


@router.websocket("/ws/match/{match_id}")
async def websocket_match_endpoint(websocket: WebSocket, match_id: str):
    """
    WebSocket endpoint for match chat
    Extracted from server.py lines 2382-2405
    """
    await manager.connect(websocket, match_id)
    try:
        while True:
            data = await websocket.receive_json()
            # Broadcast message to all connections in this match
            await manager.broadcast_to_match(match_id, data)
    except WebSocketDisconnect:
        manager.disconnect(websocket, match_id)
        logger.info(f"WebSocket disconnected from match {match_id}")


@router.websocket("/ws/user/{user_id}")
async def websocket_user_endpoint(websocket: WebSocket, user_id: str):
    """
    WebSocket endpoint for user notifications
    Extracted from server.py lines 2407-2430
    """
    await manager.connect_user(websocket, user_id)
    try:
        while True:
            # Keep connection alive, receive pings
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        manager.disconnect_user(user_id)
        logger.info(f"User {user_id} WebSocket disconnected")

