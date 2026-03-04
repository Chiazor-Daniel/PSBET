"""
WebSocket Connection Manager
Handles real-time connections for match chat and user notifications
"""
import json
import logging
from typing import Dict, Set
from datetime import datetime, timezone
from fastapi import WebSocket

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Manages WebSocket connections for matches and users"""
    
    def __init__(self):
        # match_id -> set of websocket connections
        self.active_connections: Dict[str, Set[WebSocket]] = {}
        # user_id -> websocket connection (for user-specific notifications)
        self.user_connections: Dict[str, WebSocket] = {}
    
    async def connect(self, websocket: WebSocket, match_id: str):
        """
        Connect a websocket to a match room
        
        Args:
            websocket: WebSocket connection
            match_id: Match ID to join
        """
        await websocket.accept()
        if match_id not in self.active_connections:
            self.active_connections[match_id] = set()
        self.active_connections[match_id].add(websocket)
        logger.info(f"WebSocket connected to match: {match_id}")
    
    async def connect_user(self, websocket: WebSocket, user_id: str):
        """
        Connect a websocket for user-specific notifications
        
        Args:
            websocket: WebSocket connection
            user_id: User ID
        """
        await websocket.accept()
        self.user_connections[user_id] = websocket
        logger.info(f"User WebSocket connected: {user_id}")
    
    def disconnect(self, websocket: WebSocket, match_id: str):
        """
        Disconnect a websocket from a match room
        
        Args:
            websocket: WebSocket connection
            match_id: Match ID to leave
        """
        if match_id in self.active_connections:
            self.active_connections[match_id].discard(websocket)
            if not self.active_connections[match_id]:
                del self.active_connections[match_id]
            logger.info(f"WebSocket disconnected from match: {match_id}")
    
    def disconnect_user(self, user_id: str):
        """
        Disconnect a user's websocket
        
        Args:
            user_id: User ID
        """
        if user_id in self.user_connections:
            del self.user_connections[user_id]
            logger.info(f"User WebSocket disconnected: {user_id}")
    
    async def broadcast_to_match(self, match_id: str, message: dict):
        """
        Send message to all connections in a match room
        
        Args:
            match_id: Match ID
            message: Message dict to send
        """
        if match_id in self.active_connections:
            message_json = json.dumps(message)
            dead_connections = set()
            
            for connection in self.active_connections[match_id]:
                try:
                    await connection.send_text(message_json)
                except Exception as e:
                    logger.warning(f"Failed to send message to connection: {e}")
                    dead_connections.add(connection)
            
            # Clean up dead connections
            for conn in dead_connections:
                self.active_connections[match_id].discard(conn)
    
    async def send_to_user(self, user_id: str, message: dict):
        """
        Send notification to a specific user
        
        Args:
            user_id: User ID
            message: Message dict to send
        """
        if user_id in self.user_connections:
            try:
                await self.user_connections[user_id].send_text(json.dumps(message))
            except Exception as e:
                logger.warning(f"Failed to send message to user {user_id}: {e}")
                del self.user_connections[user_id]
    
    async def notify_user(self, user_id: str, notification_type: str, data: dict):
        """
        Send real-time notification to a user if connected
        
        Args:
            user_id: User ID
            notification_type: Type of notification
            data: Notification data
        """
        await self.send_to_user(user_id, {
            "type": notification_type,
            "data": data,
            "timestamp": datetime.now(timezone.utc).isoformat()
        })


# Global connection manager instance
manager = ConnectionManager()

