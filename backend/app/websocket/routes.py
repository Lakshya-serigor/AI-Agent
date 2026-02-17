"""
WebSocket routes for real-time thread collaboration.
"""
import json
from uuid import UUID
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import get_db
from app.services import ThreadService
from app.websocket.connection_manager import (
    get_connection_manager,
    ConnectionManager,
    EventType,
    WebSocketEvent,
)

router = APIRouter(tags=["websocket"])

# Mock user for development (authentication removed)
MOCK_USER_EMAIL = "dev@serigor.com"


@router.websocket("/ws/threads/{thread_id}")
async def websocket_thread(
    websocket: WebSocket,
    thread_id: str,
    user_email: str = Query(default=MOCK_USER_EMAIL),
):
    """
    WebSocket endpoint for real-time thread collaboration.
    
    Connect: ws://localhost:8000/ws/threads/{thread_id}?user_email=user@example.com
    
    Client -> Server messages:
    - {"type": "typing.start"}
    - {"type": "typing.stop"}
    - {"type": "ping"}
    
    Server -> Client messages:
    - {"type": "connection.established", ...}
    - {"type": "message.new", ...}
    - {"type": "typing.start", "data": {"user_email": "..."}}
    - {"type": "presence.update", ...}
    - {"type": "agent.progress", ...}
    """
    manager = get_connection_manager()
    
    # Connect to the thread
    connected = await manager.connect(websocket, thread_id, user_email)
    if not connected:
        return
    
    try:
        while True:
            # Receive message from client
            data = await websocket.receive_text()
            
            try:
                message = json.loads(data)
                msg_type = message.get("type", "")
                
                # Handle different message types
                if msg_type == "typing.start":
                    await manager.set_typing(thread_id, user_email, True)
                
                elif msg_type == "typing.stop":
                    await manager.set_typing(thread_id, user_email, False)
                
                elif msg_type == "ping":
                    # Respond with pong
                    await manager.send_personal(
                        websocket,
                        WebSocketEvent(
                            type=EventType.CONNECTED,
                            thread_id=thread_id,
                            data={"message": "pong"}
                        )
                    )
                
                elif msg_type == "presence.request":
                    # Send current presence info
                    online_users = manager.get_online_users(thread_id)
                    typing_users = manager.get_typing_users(thread_id)
                    await manager.send_personal(
                        websocket,
                        WebSocketEvent(
                            type=EventType.PRESENCE_UPDATE,
                            thread_id=thread_id,
                            data={
                                "online_users": list(online_users),
                                "typing_users": list(typing_users)
                            }
                        )
                    )
                
            except json.JSONDecodeError:
                # Invalid JSON, ignore
                pass
                
    except WebSocketDisconnect:
        await manager.disconnect(websocket)
    except Exception as e:
        await manager.disconnect(websocket)


async def broadcast_new_message(
    thread_id: str,
    message_data: dict,
    sender_email: str
):
    """Helper to broadcast a new message to all thread members."""
    manager = get_connection_manager()
    await manager.broadcast_to_thread(
        thread_id,
        WebSocketEvent(
            type=EventType.MESSAGE_NEW,
            thread_id=thread_id,
            data=message_data,
            sender=sender_email
        )
    )


async def broadcast_message_updated(
    thread_id: str,
    message_data: dict,
    sender_email: str
):
    """Helper to broadcast a message update to all thread members."""
    manager = get_connection_manager()
    await manager.broadcast_to_thread(
        thread_id,
        WebSocketEvent(
            type=EventType.MESSAGE_UPDATED,
            thread_id=thread_id,
            data=message_data,
            sender=sender_email
        )
    )


async def broadcast_message_deleted(
    thread_id: str,
    message_id: str,
    sender_email: str
):
    """Helper to broadcast a message deletion to all thread members."""
    manager = get_connection_manager()
    await manager.broadcast_to_thread(
        thread_id,
        WebSocketEvent(
            type=EventType.MESSAGE_DELETED,
            thread_id=thread_id,
            data={"message_id": message_id},
            sender=sender_email
        )
    )


async def broadcast_agent_status(
    thread_id: str,
    agent_run_id: str,
    status: str,
    progress: int = None,
    result: dict = None,
    error: str = None
):
    """Helper to broadcast agent status updates."""
    manager = get_connection_manager()
    
    event_type_map = {
        "running": EventType.AGENT_STARTED,
        "progress": EventType.AGENT_PROGRESS,
        "completed": EventType.AGENT_COMPLETED,
        "failed": EventType.AGENT_FAILED,
    }
    
    event_type = event_type_map.get(status, EventType.AGENT_PROGRESS)
    
    data = {
        "agent_run_id": agent_run_id,
        "status": status,
    }
    
    if progress is not None:
        data["progress"] = progress
    if result is not None:
        data["result"] = result
    if error is not None:
        data["error"] = error
    
    await manager.broadcast_to_thread(
        thread_id,
        WebSocketEvent(
            type=event_type,
            thread_id=thread_id,
            data=data
        )
    )
