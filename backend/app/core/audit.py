"""
Audit Logging System - Tracks all sensitive operations for compliance and debugging.
"""
import json
import logging
from typing import Optional, Dict, Any, List
from datetime import datetime
from uuid import UUID, uuid4
from enum import Enum
from dataclasses import dataclass, asdict
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, text
from fastapi import Request
import asyncio

logger = logging.getLogger(__name__)


class AuditAction(str, Enum):
    """Types of auditable actions."""
    # Thread actions
    THREAD_CREATE = "thread.create"
    THREAD_UPDATE = "thread.update"
    THREAD_DELETE = "thread.delete"
    THREAD_VIEW = "thread.view"
    
    # Message actions
    MESSAGE_CREATE = "message.create"
    MESSAGE_UPDATE = "message.update"
    MESSAGE_DELETE = "message.delete"
    
    # Member actions
    MEMBER_ADD = "member.add"
    MEMBER_REMOVE = "member.remove"
    MEMBER_ROLE_CHANGE = "member.role_change"
    
    # Agent actions
    AGENT_RUN = "agent.run"
    AGENT_COMPLETE = "agent.complete"
    AGENT_FAIL = "agent.fail"
    AGENT_CANCEL = "agent.cancel"
    
    # Search actions
    SEARCH_EXECUTE = "search.execute"
    
    # Auth actions
    AUTH_LOGIN = "auth.login"
    AUTH_LOGOUT = "auth.logout"
    AUTH_FAILED = "auth.failed"
    
    # Admin actions
    ADMIN_ACTION = "admin.action"
    DATA_EXPORT = "data.export"
    
    # Privacy actions
    PRIVACY_CHANGE = "privacy.change"
    MESSAGE_SHARE = "message.share"


class AuditLevel(str, Enum):
    """Audit log severity levels."""
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass
class AuditEntry:
    """Represents an audit log entry."""
    id: str
    timestamp: str
    action: str
    level: str
    actor_email: str
    actor_ip: Optional[str]
    resource_type: str
    resource_id: Optional[str]
    thread_id: Optional[str]
    details: Dict[str, Any]
    outcome: str  # success, failure, denied
    duration_ms: Optional[int]
    metadata: Dict[str, Any]
    
    def to_dict(self) -> dict:
        return asdict(self)
    
    def to_json(self) -> str:
        return json.dumps(self.to_dict(), default=str)


class AuditLogger:
    """
    Centralized audit logging system.
    
    Features:
    - Structured logging for all sensitive operations
    - Async batched writes for performance
    - Support for multiple backends (DB, file, external)
    - Query API for compliance reports
    """
    
    def __init__(
        self,
        session: Optional[AsyncSession] = None,
        batch_size: int = 100,
        flush_interval: float = 5.0,
    ):
        self.session = session
        self.batch_size = batch_size
        self.flush_interval = flush_interval
        self._buffer: List[AuditEntry] = []
        self._lock = asyncio.Lock()
        self._flush_task: Optional[asyncio.Task] = None
    
    async def log(
        self,
        action: AuditAction,
        actor_email: str,
        resource_type: str,
        resource_id: Optional[str] = None,
        thread_id: Optional[UUID] = None,
        details: Optional[Dict[str, Any]] = None,
        outcome: str = "success",
        level: AuditLevel = AuditLevel.INFO,
        actor_ip: Optional[str] = None,
        duration_ms: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        """
        Log an audit event.
        
        Args:
            action: The action being audited
            actor_email: Who performed the action
            resource_type: Type of resource affected (thread, message, etc.)
            resource_id: ID of the affected resource
            thread_id: Thread context (if applicable)
            details: Additional action-specific details
            outcome: success, failure, or denied
            level: Severity level
            actor_ip: IP address of the actor
            duration_ms: How long the operation took
            metadata: Additional metadata
        """
        entry = AuditEntry(
            id=str(uuid4()),
            timestamp=datetime.utcnow().isoformat(),
            action=action.value,
            level=level.value,
            actor_email=actor_email,
            actor_ip=actor_ip,
            resource_type=resource_type,
            resource_id=str(resource_id) if resource_id else None,
            thread_id=str(thread_id) if thread_id else None,
            details=details or {},
            outcome=outcome,
            duration_ms=duration_ms,
            metadata=metadata or {},
        )
        
        # Log to standard logger as well
        log_message = (
            f"AUDIT: {action.value} | actor={actor_email} | "
            f"resource={resource_type}:{resource_id} | outcome={outcome}"
        )
        
        if level == AuditLevel.ERROR:
            logger.error(log_message)
        elif level == AuditLevel.WARNING:
            logger.warning(log_message)
        else:
            logger.info(log_message)
        
        # Add to buffer
        async with self._lock:
            self._buffer.append(entry)
            
            # Flush if buffer is full
            if len(self._buffer) >= self.batch_size:
                await self._flush()
    
    async def _flush(self):
        """Flush buffered entries to storage."""
        if not self._buffer:
            return
        
        entries = self._buffer.copy()
        self._buffer.clear()
        
        # Write to database if session available
        if self.session:
            try:
                await self._write_to_db(entries)
            except Exception as e:
                logger.error(f"Failed to write audit logs to DB: {e}")
                # Fall back to file logging
                await self._write_to_file(entries)
        else:
            await self._write_to_file(entries)
    
    async def _write_to_db(self, entries: List[AuditEntry]):
        """Write entries to database."""
        # Batch insert using raw SQL for performance
        values = []
        for entry in entries:
            values.append(f"""(
                '{entry.id}',
                '{entry.timestamp}',
                '{entry.action}',
                '{entry.level}',
                '{entry.actor_email}',
                {f"'{entry.actor_ip}'" if entry.actor_ip else 'NULL'},
                '{entry.resource_type}',
                {f"'{entry.resource_id}'" if entry.resource_id else 'NULL'},
                {f"'{entry.thread_id}'" if entry.thread_id else 'NULL'},
                '{json.dumps(entry.details)}',
                '{entry.outcome}',
                {entry.duration_ms if entry.duration_ms else 'NULL'},
                '{json.dumps(entry.metadata)}'
            )""")
        
        if values:
            # Note: This assumes audit_logs table exists
            # The table should be created in the database schema
            query = f"""
                INSERT INTO audit_logs (
                    id, timestamp, action, level, actor_email, actor_ip,
                    resource_type, resource_id, thread_id, details, outcome,
                    duration_ms, metadata
                ) VALUES {','.join(values)}
            """
            try:
                await self.session.execute(text(query))
                await self.session.commit()
            except Exception as e:
                logger.error(f"DB write failed: {e}")
                raise
    
    async def _write_to_file(self, entries: List[AuditEntry]):
        """Write entries to log file as fallback."""
        for entry in entries:
            logger.info(f"AUDIT_ENTRY: {entry.to_json()}")
    
    async def start_auto_flush(self):
        """Start background task to periodically flush buffer."""
        if self._flush_task is None:
            self._flush_task = asyncio.create_task(self._auto_flush_loop())
    
    async def _auto_flush_loop(self):
        """Background loop to flush buffer periodically."""
        while True:
            await asyncio.sleep(self.flush_interval)
            async with self._lock:
                await self._flush()
    
    async def stop_auto_flush(self):
        """Stop the auto-flush task and do a final flush."""
        if self._flush_task:
            self._flush_task.cancel()
            try:
                await self._flush_task
            except asyncio.CancelledError:
                pass
            self._flush_task = None
        
        # Final flush
        async with self._lock:
            await self._flush()
    
    # Convenience methods for common actions
    
    async def log_thread_action(
        self,
        action: AuditAction,
        actor_email: str,
        thread_id: UUID,
        thread_name: Optional[str] = None,
        details: Optional[Dict] = None,
        outcome: str = "success",
    ):
        """Log a thread-related action."""
        await self.log(
            action=action,
            actor_email=actor_email,
            resource_type="thread",
            resource_id=str(thread_id),
            thread_id=thread_id,
            details={"thread_name": thread_name, **(details or {})},
            outcome=outcome,
        )
    
    async def log_message_action(
        self,
        action: AuditAction,
        actor_email: str,
        message_id: UUID,
        thread_id: UUID,
        details: Optional[Dict] = None,
        outcome: str = "success",
    ):
        """Log a message-related action."""
        await self.log(
            action=action,
            actor_email=actor_email,
            resource_type="message",
            resource_id=str(message_id),
            thread_id=thread_id,
            details=details,
            outcome=outcome,
        )
    
    async def log_agent_action(
        self,
        action: AuditAction,
        actor_email: str,
        run_id: UUID,
        thread_id: UUID,
        agent_type: str,
        tokens_used: Optional[int] = None,
        cost: Optional[float] = None,
        details: Optional[Dict] = None,
        outcome: str = "success",
    ):
        """Log an agent-related action."""
        await self.log(
            action=action,
            actor_email=actor_email,
            resource_type="agent_run",
            resource_id=str(run_id),
            thread_id=thread_id,
            details={
                "agent_type": agent_type,
                "tokens_used": tokens_used,
                "cost": cost,
                **(details or {}),
            },
            outcome=outcome,
        )
    
    async def log_auth_action(
        self,
        action: AuditAction,
        actor_email: str,
        actor_ip: Optional[str] = None,
        details: Optional[Dict] = None,
        outcome: str = "success",
    ):
        """Log an authentication action."""
        level = AuditLevel.WARNING if outcome == "failure" else AuditLevel.INFO
        await self.log(
            action=action,
            actor_email=actor_email,
            resource_type="auth",
            details=details,
            outcome=outcome,
            level=level,
            actor_ip=actor_ip,
        )


# Request context helper
def get_client_ip(request: Request) -> Optional[str]:
    """Extract client IP from request, handling proxies."""
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client:
        return request.client.host
    return None


# Global audit logger instance
_audit_logger: Optional[AuditLogger] = None


def get_audit_logger(session: Optional[AsyncSession] = None) -> AuditLogger:
    """Get or create the global audit logger."""
    global _audit_logger
    if _audit_logger is None:
        _audit_logger = AuditLogger(session)
    elif session and _audit_logger.session is None:
        _audit_logger.session = session
    return _audit_logger


async def init_audit_logger(session: AsyncSession):
    """Initialize and start the audit logger."""
    global _audit_logger
    _audit_logger = AuditLogger(session)
    await _audit_logger.start_auto_flush()
    return _audit_logger


async def shutdown_audit_logger():
    """Gracefully shut down the audit logger."""
    global _audit_logger
    if _audit_logger:
        await _audit_logger.stop_auto_flush()
