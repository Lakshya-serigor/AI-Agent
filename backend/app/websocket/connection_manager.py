"""
WebSocket Connection Manager for real-time thread collaboration.
"""
import asyncio
import json
from typing import Dict, Set, Optional, Any
from datetime import datetime
from fastapi import WebSocket, WebSocketDisconnect
from dataclasses import dataclass, field
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class EventType(str, Enum):
    """WebSocket event types."""
    # Connection events
    CONNECTED = "connection.established"
    DISCONNECTED = "connection.closed"
    ERROR = "connection.error"
    
    # Message events
    MESSAGE_NEW = "message.new"
    MESSAGE_UPDATED = "message.updated"
    MESSAGE_DELETED = "message.deleted"
    
    # Typing events
    TYPING_START = "typing.start"
    TYPING_STOP = "typing.stop"
    
    # Presence events
    USER_JOINED = "presence.joined"
    USER_LEFT = "presence.left"
    PRESENCE_UPDATE = "presence.update"
    
    # Agent events
    AGENT_STARTED = "agent.started"
    AGENT_PROGRESS = "agent.progress"
    AGENT_COMPLETED = "agent.completed"
    AGENT_FAILED = "agent.failed"
    
    # Thread events
    THREAD_UPDATED = "thread.updated"
    MEMBER_ADDED = "thread.member_added"
    MEMBER_REMOVED = "thread.member_removed"


@dataclass
class WebSocketEvent:
    """Structure for WebSocket events."""
    type: EventType
    thread_id: str
    data: Dict[str, Any]
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    sender: Optional[str] = None
    
    def to_json(self) -> str:
        return json.dumps({
            "type": self.type.value,
            "thread_id": self.thread_id,
            "data": self.data,
            "timestamp": self.timestamp,
            "sender": self.sender
        })


@dataclass
class ConnectionInfo:
    """Information about a WebSocket connection."""
    websocket: WebSocket
    user_email: str
    thread_id: str
    connected_at: datetime = field(default_factory=datetime.utcnow)


class ConnectionManager:
    """
    Manages WebSocket connections for real-time collaboration.
    
    Supports:
    - Multiple users per thread
    - Multiple threads per user
    - Broadcasting to thread members
    - Typing indicators
    - Presence tracking
    """
    
    def __init__(self):
        # thread_id -> set of ConnectionInfo
        self._thread_connections: Dict[str, Set[WebSocket]] = {}
        # websocket -> ConnectionInfo
        self._connection_info: Dict[WebSocket, ConnectionInfo] = {}
        # thread_id -> set of user emails currently online
        self._thread_presence: Dict[str, Set[str]] = {}
        # thread_id -> user_email -> typing status
        self._typing_status: Dict[str, Dict[str, bool]] = {}
        # Lock for thread-safe operations
        self._lock = asyncio.Lock()
    
    async def connect(
        self,
        websocket: WebSocket,
        thread_id: str,
        user_email: str
    ) -> bool:
        """
        Accept a new WebSocket connection and register it.
        
        Returns True if connection successful, False otherwise.
        """
        try:
            await websocket.accept()
            
            async with self._lock:
                # Create connection info
                conn_info = ConnectionInfo(
                    websocket=websocket,
                    user_email=user_email,
                    thread_id=thread_id
                )
                
                # Register in thread connections
                if thread_id not in self._thread_connections:
                    self._thread_connections[thread_id] = set()
                self._thread_connections[thread_id].add(websocket)
                
                # Store connection info
                self._connection_info[websocket] = conn_info
                
                # Update presence
                if thread_id not in self._thread_presence:
                    self._thread_presence[thread_id] = set()
                self._thread_presence[thread_id].add(user_email)
                
                # Initialize typing status
                if thread_id not in self._typing_status:
                    self._typing_status[thread_id] = {}
                self._typing_status[thread_id][user_email] = False
            
            # Notify others that user joined
            await self.broadcast_to_thread(
                thread_id,
                WebSocketEvent(
                    type=EventType.USER_JOINED,
                    thread_id=thread_id,
                    data={
                        "user_email": user_email,
                        "online_users": list(self._thread_presence.get(thread_id, set()))
                    },
                    sender=user_email
                ),
                exclude_sender=websocket
            )
            
            # Send connection confirmation to the user
            await self.send_personal(
                websocket,
                WebSocketEvent(
                    type=EventType.CONNECTED,
                    thread_id=thread_id,
                    data={
                        "message": "Connected to thread",
                        "online_users": list(self._thread_presence.get(thread_id, set()))
                    }
                )
            )
            
            logger.info(f"User {user_email} connected to thread {thread_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to connect: {e}")
            return False
    
    async def disconnect(self, websocket: WebSocket):
        """Remove a WebSocket connection."""
        async with self._lock:
            conn_info = self._connection_info.get(websocket)
            if not conn_info:
                return
            
            thread_id = conn_info.thread_id
            user_email = conn_info.user_email
            
            # Remove from thread connections
            if thread_id in self._thread_connections:
                self._thread_connections[thread_id].discard(websocket)
                if not self._thread_connections[thread_id]:
                    del self._thread_connections[thread_id]
            
            # Remove connection info
            del self._connection_info[websocket]
            
            # Check if user has other connections to this thread
            user_still_connected = any(
                info.user_email == user_email and info.thread_id == thread_id
                for info in self._connection_info.values()
            )
            
            # Update presence only if user has no other connections
            if not user_still_connected:
                if thread_id in self._thread_presence:
                    self._thread_presence[thread_id].discard(user_email)
                
                # Clean up typing status
                if thread_id in self._typing_status:
                    self._typing_status[thread_id].pop(user_email, None)
                
                # Notify others
                await self.broadcast_to_thread(
                    thread_id,
                    WebSocketEvent(
                        type=EventType.USER_LEFT,
                        thread_id=thread_id,
                        data={
                            "user_email": user_email,
                            "online_users": list(self._thread_presence.get(thread_id, set()))
                        },
                        sender=user_email
                    )
                )
            
            logger.info(f"User {user_email} disconnected from thread {thread_id}")
    
    async def send_personal(
        self,
        websocket: WebSocket,
        event: WebSocketEvent
    ):
        """Send a message to a specific connection."""
        try:
            await websocket.send_text(event.to_json())
        except Exception as e:
            logger.error(f"Failed to send personal message: {e}")
            await self.disconnect(websocket)
    
    async def broadcast_to_thread(
        self,
        thread_id: str,
        event: WebSocketEvent,
        exclude_sender: Optional[WebSocket] = None
    ):
        """Broadcast a message to all connections in a thread."""
        if thread_id not in self._thread_connections:
            return
        
        disconnected = []
        message = event.to_json()
        
        for websocket in self._thread_connections[thread_id].copy():
            if websocket == exclude_sender:
                continue
            try:
                await websocket.send_text(message)
            except Exception as e:
                logger.error(f"Failed to broadcast: {e}")
                disconnected.append(websocket)
        
        # Clean up disconnected sockets
        for ws in disconnected:
            await self.disconnect(ws)
    
    async def broadcast_to_user(
        self,
        user_email: str,
        event: WebSocketEvent
    ):
        """Broadcast a message to all connections of a specific user."""
        message = event.to_json()
        disconnected = []
        
        for websocket, info in self._connection_info.items():
            if info.user_email == user_email:
                try:
                    await websocket.send_text(message)
                except Exception:
                    disconnected.append(websocket)
        
        for ws in disconnected:
            await self.disconnect(ws)
    
    async def set_typing(
        self,
        thread_id: str,
        user_email: str,
        is_typing: bool
    ):
        """Update typing status and broadcast to thread."""
        if thread_id not in self._typing_status:
            self._typing_status[thread_id] = {}
        
        # Only broadcast if status changed
        current_status = self._typing_status[thread_id].get(user_email, False)
        if current_status == is_typing:
            return
        
        self._typing_status[thread_id][user_email] = is_typing
        
        event_type = EventType.TYPING_START if is_typing else EventType.TYPING_STOP
        await self.broadcast_to_thread(
            thread_id,
            WebSocketEvent(
                type=event_type,
                thread_id=thread_id,
                data={"user_email": user_email},
                sender=user_email
            )
        )
    
    def get_online_users(self, thread_id: str) -> Set[str]:
        """Get set of online users in a thread."""
        return self._thread_presence.get(thread_id, set()).copy()
    
    def get_typing_users(self, thread_id: str) -> Set[str]:
        """Get set of users currently typing in a thread."""
        if thread_id not in self._typing_status:
            return set()
        return {
            user for user, typing in self._typing_status[thread_id].items()
            if typing
        }
    
    def get_connection_count(self, thread_id: Optional[str] = None) -> int:
        """Get number of active connections."""
        if thread_id:
            return len(self._thread_connections.get(thread_id, set()))
        return len(self._connection_info)
    
    # Agent event methods
    async def broadcast_agent_started(
        self,
        thread_id: str,
        run_id: str,
        agent_type: str,
        triggered_by: str,
        query: str,
    ):
        """Broadcast that an agent run has started."""
        await self.broadcast_to_thread(
            thread_id,
            WebSocketEvent(
                type=EventType.AGENT_STARTED,
                thread_id=thread_id,
                data={
                    "run_id": run_id,
                    "agent_type": agent_type,
                    "triggered_by": triggered_by,
                    "query": query[:200],  # Truncate for broadcast
                },
                sender=f"agent:{agent_type}"
            )
        )
    
    async def broadcast_agent_progress(
        self,
        thread_id: str,
        run_id: str,
        agent_type: str,
        content_chunk: str,
        tokens_so_far: int = 0,
    ):
        """Broadcast agent progress (streaming content)."""
        await self.broadcast_to_thread(
            thread_id,
            WebSocketEvent(
                type=EventType.AGENT_PROGRESS,
                thread_id=thread_id,
                data={
                    "run_id": run_id,
                    "agent_type": agent_type,
                    "content": content_chunk,
                    "tokens": tokens_so_far,
                },
                sender=f"agent:{agent_type}"
            )
        )
    
    async def broadcast_agent_completed(
        self,
        thread_id: str,
        run_id: str,
        agent_type: str,
        content: str,
        tokens_used: int,
        cost_estimate: float,
        message_id: Optional[str] = None,
    ):
        """Broadcast that an agent run has completed."""
        await self.broadcast_to_thread(
            thread_id,
            WebSocketEvent(
                type=EventType.AGENT_COMPLETED,
                thread_id=thread_id,
                data={
                    "run_id": run_id,
                    "agent_type": agent_type,
                    "content": content,
                    "tokens_used": tokens_used,
                    "cost_estimate": cost_estimate,
                    "message_id": message_id,
                },
                sender=f"agent:{agent_type}"
            )
        )
    
    async def broadcast_agent_failed(
        self,
        thread_id: str,
        run_id: str,
        agent_type: str,
        error: str,
    ):
        """Broadcast that an agent run has failed."""
        await self.broadcast_to_thread(
            thread_id,
            WebSocketEvent(
                type=EventType.AGENT_FAILED,
                thread_id=thread_id,
                data={
                    "run_id": run_id,
                    "agent_type": agent_type,
                    "error": error,
                },
                sender=f"agent:{agent_type}"
            )
        )


# Global connection manager instance
manager = ConnectionManager()


def get_connection_manager() -> ConnectionManager:
    """Get the global connection manager instance."""
    return manager
