"""Core module exports."""
from app.core.config import get_settings, Settings
from app.core.database import get_db, Base, init_db, close_db

# Security and permissions
from app.core.permissions import (
    ThreadRole,
    Permission,
    PermissionChecker,
    PermissionDeniedError,
    get_permission_checker,
)
from app.core.privacy import (
    MessagePrivacy,
    PrivacyManager,
    get_privacy_manager,
)
from app.core.rate_limit import (
    RateLimitMiddleware,
    AgentCostLimiter,
    get_agent_cost_limiter,
)
from app.core.audit import (
    AuditAction,
    AuditLogger,
    get_audit_logger,
    init_audit_logger,
    shutdown_audit_logger,
)
from app.core.sanitization import Sanitizer
from app.core.middleware import setup_security_middleware

__all__ = [
    # Config & DB
    "get_settings",
    "Settings",
    "get_db",
    "Base",
    "init_db",
    "close_db",
    # Permissions
    "ThreadRole",
    "Permission",
    "PermissionChecker",
    "PermissionDeniedError",
    "get_permission_checker",
    # Privacy
    "MessagePrivacy",
    "PrivacyManager",
    "get_privacy_manager",
    # Rate Limiting
    "RateLimitMiddleware",
    "AgentCostLimiter",
    "get_agent_cost_limiter",
    # Audit
    "AuditAction",
    "AuditLogger",
    "get_audit_logger",
    "init_audit_logger",
    "shutdown_audit_logger",
    # Sanitization
    "Sanitizer",
    # Middleware
    "setup_security_middleware",
]
