from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends
from fastapi.security import HTTPBearer
from app.core.auth import verify_token
from app.models.user import User
from app.core.database import get_db
from sqlalchemy.orm import Session
import json
import logging

logger = logging.getLogger(__name__)
router = APIRouter()

class ConnectionManager:
    def __init__(self):
        self.active_connections: dict = {}  # user_id -> WebSocket
    
    async def connect(self, websocket: WebSocket, user_id: int):
        await websocket.accept()
        self.active_connections[user_id] = websocket
        logger.info(f"User {user_id} connected to WebSocket")
    
    def disconnect(self, user_id: int):
        if user_id in self.active_connections:
            del self.active_connections[user_id]
            logger.info(f"User {user_id} disconnected from WebSocket")
    
    async def send_progress_update(self, user_id: int, data: dict):
        if user_id in self.active_connections:
            try:
                await self.active_connections[user_id].send_text(json.dumps(data))
            except Exception as e:
                logger.error(f"Error sending progress update to user {user_id}: {e}")
                self.disconnect(user_id)

manager = ConnectionManager()

@router.websocket("/ws/{file_id}")
async def websocket_endpoint(
    websocket: WebSocket,
    file_id: str,
    token: str = None
):
    """WebSocket endpoint for real-time file progress updates"""
    
    try:
        # Accept the connection first
        await websocket.accept()
        
        # Get token from query parameters
        if not token:
            await websocket.close(code=4001, reason="Token required")
            return
        
        # Verify token
        token_data = verify_token(token)
        if not token_data:
            await websocket.close(code=4001, reason="Invalid token")
            return
        
        # Get user from database
        db = next(get_db())
        user = db.query(User).filter(User.username == token_data.username).first()
        if not user:
            await websocket.close(code=4001, reason="User not found")
            return
        
        # Connect to manager
        await manager.connect(websocket, user.id)
        
        # Send initial connection confirmation
        await websocket.send_text(json.dumps({
            "type": "connection",
            "message": "Connected to progress updates",
            "file_id": file_id
        }))
        
        # Keep connection alive and handle messages
        while True:
            try:
                # Wait for messages (ping/pong for keep-alive)
                data = await websocket.receive_text()
                message = json.loads(data)
                
                if message.get("type") == "ping":
                    await websocket.send_text(json.dumps({"type": "pong"}))
                    
            except WebSocketDisconnect:
                manager.disconnect(user.id)
                break
            except Exception as e:
                logger.error(f"WebSocket error: {e}")
                break
                
    except Exception as e:
        logger.error(f"WebSocket connection error: {e}")
        try:
            await websocket.close(code=4000, reason="Internal error")
        except:
            pass
    finally:
        try:
            db.close()
        except:
            pass

# Function to send progress updates to connected clients
async def send_progress_update(user_id: int, file_id: str, progress: int, status: str):
    """Send progress update to connected WebSocket clients"""
    await manager.send_progress_update(user_id, {
        "type": "progress_update",
        "file_id": file_id,
        "progress": progress,
        "status": status
    })
