"""
Rate Limiting Middleware - Prevents abuse and ensures fair usage.
"""
import time
import hashlib
from typing import Optional, Dict, Callable
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from fastapi import Request, HTTPException, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
import logging
import asyncio

logger = logging.getLogger(__name__)


@dataclass
class RateLimitConfig:
    """Configuration for a rate limit."""
    requests: int           # Number of requests allowed
    window_seconds: int     # Time window in seconds
    burst_limit: Optional[int] = None  # Optional burst allowance
    

@dataclass
class RateLimitEntry:
    """Tracks rate limit state for a key."""
    tokens: float
    last_update: float
    request_count: int = 0
    first_request: float = field(default_factory=time.time)


# Default rate limit configurations
DEFAULT_LIMITS = {
    # General API limits
    "default": RateLimitConfig(requests=100, window_seconds=60),
    
    # Authentication endpoints (stricter)
    "auth": RateLimitConfig(requests=10, window_seconds=60),
    
    # Agent runs (expensive operations)
    "agent_run": RateLimitConfig(requests=20, window_seconds=60),
    
    # Search (moderate)
    "search": RateLimitConfig(requests=50, window_seconds=60),
    
    # WebSocket connections
    "websocket": RateLimitConfig(requests=5, window_seconds=60),
    
    # Message posting
    "message_post": RateLimitConfig(requests=60, window_seconds=60),
    
    # File uploads
    "upload": RateLimitConfig(requests=10, window_seconds=60),
}

# Endpoint to limit mapping
ENDPOINT_LIMITS = {
    "/api/v1/auth/": "auth",
    "/api/v1/threads/{thread_id}/agents/run": "agent_run",
    "/api/v1/threads/{thread_id}/search": "search",
    "/api/v1/threads/{thread_id}/messages": "message_post",
    "/ws/": "websocket",
}


class TokenBucketRateLimiter:
    """
    Token bucket rate limiter with sliding window.
    
    Features:
    - Smooth rate limiting with token bucket algorithm
    - Supports burst allowance
    - Per-key tracking (by IP or user)
    - Memory-efficient cleanup of old entries
    """
    
    def __init__(
        self,
        config: RateLimitConfig,
        cleanup_interval: int = 300,  # 5 minutes
    ):
        self.config = config
        self.entries: Dict[str, RateLimitEntry] = {}
        self.cleanup_interval = cleanup_interval
        self.last_cleanup = time.time()
        self._lock = asyncio.Lock()
    
    async def is_allowed(self, key: str) -> tuple[bool, dict]:
        """
        Check if a request is allowed.
        
        Args:
            key: Unique identifier for rate limiting (e.g., IP or user email)
            
        Returns:
            Tuple of (allowed: bool, info: dict with rate limit info)
        """
        async with self._lock:
            now = time.time()
            
            # Cleanup old entries periodically
            if now - self.last_cleanup > self.cleanup_interval:
                self._cleanup_old_entries(now)
                self.last_cleanup = now
            
            # Get or create entry
            if key not in self.entries:
                self.entries[key] = RateLimitEntry(
                    tokens=float(self.config.requests),
                    last_update=now,
                )
            
            entry = self.entries[key]
            
            # Refill tokens based on time passed
            time_passed = now - entry.last_update
            refill_rate = self.config.requests / self.config.window_seconds
            entry.tokens = min(
                self.config.requests,
                entry.tokens + (time_passed * refill_rate)
            )
            entry.last_update = now
            
            # Check if request is allowed
            if entry.tokens >= 1:
                entry.tokens -= 1
                entry.request_count += 1
                
                info = self._get_rate_limit_info(entry, now)
                return True, info
            else:
                info = self._get_rate_limit_info(entry, now)
                # Calculate retry after
                tokens_needed = 1 - entry.tokens
                info["retry_after"] = int(tokens_needed / refill_rate) + 1
                return False, info
    
    def _get_rate_limit_info(self, entry: RateLimitEntry, now: float) -> dict:
        """Get rate limit headers info."""
        return {
            "limit": self.config.requests,
            "remaining": max(0, int(entry.tokens)),
            "reset": int(now + self.config.window_seconds),
            "window": self.config.window_seconds,
        }
    
    def _cleanup_old_entries(self, now: float):
        """Remove stale entries to free memory."""
        cutoff = now - (self.config.window_seconds * 2)
        keys_to_remove = [
            key for key, entry in self.entries.items()
            if entry.last_update < cutoff
        ]
        for key in keys_to_remove:
            del self.entries[key]
        
        if keys_to_remove:
            logger.debug(f"Cleaned up {len(keys_to_remove)} rate limit entries")


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    FastAPI middleware for rate limiting requests.
    
    Features:
    - Different limits for different endpoints
    - User-based and IP-based limiting
    - Informative rate limit headers
    - Graceful handling of limit exceeded
    """
    
    def __init__(
        self,
        app,
        limits: Dict[str, RateLimitConfig] = None,
        enabled: bool = True,
        exempt_paths: list = None,
        get_user_key: Callable[[Request], Optional[str]] = None,
    ):
        super().__init__(app)
        self.enabled = enabled
        self.limits = limits or DEFAULT_LIMITS
        self.exempt_paths = exempt_paths or ["/health", "/docs", "/redoc", "/openapi.json"]
        self.get_user_key = get_user_key or self._default_get_user_key
        
        # Create rate limiters for each config
        self.limiters: Dict[str, TokenBucketRateLimiter] = {
            name: TokenBucketRateLimiter(config)
            for name, config in self.limits.items()
        }
    
    def _default_get_user_key(self, request: Request) -> Optional[str]:
        """Default key extraction - uses IP address."""
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            return forwarded.split(",")[0].strip()
        return request.client.host if request.client else "unknown"
    
    def _get_limit_name(self, path: str, method: str) -> str:
        """Determine which rate limit applies to a request."""
        # Check specific endpoint mappings
        for pattern, limit_name in ENDPOINT_LIMITS.items():
            if pattern.replace("{thread_id}", "") in path:
                return limit_name
        
        return "default"
    
    async def dispatch(self, request: Request, call_next):
        """Process request with rate limiting."""
        # Skip if disabled
        if not self.enabled:
            return await call_next(request)
        
        # Skip exempt paths
        if any(request.url.path.startswith(p) for p in self.exempt_paths):
            return await call_next(request)
        
        # Get rate limit key (user or IP)
        key = self.get_user_key(request)
        
        # Determine which limit applies
        limit_name = self._get_limit_name(request.url.path, request.method)
        limiter = self.limiters.get(limit_name, self.limiters["default"])
        
        # Create composite key including the limit name for proper isolation
        composite_key = f"{limit_name}:{key}"
        
        # Check rate limit
        allowed, info = await limiter.is_allowed(composite_key)
        
        if not allowed:
            logger.warning(
                f"Rate limit exceeded for {key} on {request.url.path} "
                f"(limit: {limit_name})"
            )
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "detail": "Rate limit exceeded",
                    "type": "rate_limit_error",
                    "limit": info["limit"],
                    "retry_after": info.get("retry_after", 60),
                },
                headers={
                    "X-RateLimit-Limit": str(info["limit"]),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(info["reset"]),
                    "Retry-After": str(info.get("retry_after", 60)),
                }
            )
        
        # Process request
        response = await call_next(request)
        
        # Add rate limit headers
        response.headers["X-RateLimit-Limit"] = str(info["limit"])
        response.headers["X-RateLimit-Remaining"] = str(info["remaining"])
        response.headers["X-RateLimit-Reset"] = str(info["reset"])
        
        return response


class AgentCostLimiter:
    """
    Special rate limiter for agent costs.
    
    Limits based on:
    - Token usage per user
    - Cost per user
    - Concurrent runs
    """
    
    def __init__(
        self,
        max_tokens_per_hour: int = 100000,
        max_cost_per_hour: float = 10.0,
        max_concurrent_runs: int = 3,
    ):
        self.max_tokens_per_hour = max_tokens_per_hour
        self.max_cost_per_hour = max_cost_per_hour
        self.max_concurrent_runs = max_concurrent_runs
        
        # Track usage: user -> (tokens, cost, timestamp)
        self.usage: Dict[str, Dict] = defaultdict(lambda: {
            "tokens": 0,
            "cost": 0.0,
            "window_start": time.time(),
            "concurrent": 0,
        })
        self._lock = asyncio.Lock()
    
    async def check_and_reserve(self, user_email: str) -> tuple[bool, str]:
        """
        Check if user can run an agent and reserve a slot.
        
        Returns:
            Tuple of (allowed: bool, reason: str if denied)
        """
        async with self._lock:
            now = time.time()
            usage = self.usage[user_email]
            
            # Reset window if needed
            if now - usage["window_start"] > 3600:  # 1 hour
                usage["tokens"] = 0
                usage["cost"] = 0.0
                usage["window_start"] = now
            
            # Check concurrent runs
            if usage["concurrent"] >= self.max_concurrent_runs:
                return False, f"Maximum concurrent runs ({self.max_concurrent_runs}) reached"
            
            # Check token limit
            if usage["tokens"] >= self.max_tokens_per_hour:
                return False, f"Hourly token limit ({self.max_tokens_per_hour}) exceeded"
            
            # Check cost limit
            if usage["cost"] >= self.max_cost_per_hour:
                return False, f"Hourly cost limit (${self.max_cost_per_hour}) exceeded"
            
            # Reserve slot
            usage["concurrent"] += 1
            return True, ""
    
    async def record_completion(
        self,
        user_email: str,
        tokens_used: int,
        cost: float,
    ):
        """Record completion of an agent run."""
        async with self._lock:
            usage = self.usage[user_email]
            usage["tokens"] += tokens_used
            usage["cost"] += cost
            usage["concurrent"] = max(0, usage["concurrent"] - 1)
    
    async def release_slot(self, user_email: str):
        """Release a concurrent slot without recording usage."""
        async with self._lock:
            usage = self.usage[user_email]
            usage["concurrent"] = max(0, usage["concurrent"] - 1)
    
    def get_user_usage(self, user_email: str) -> dict:
        """Get current usage stats for a user."""
        usage = self.usage[user_email]
        now = time.time()
        
        window_remaining = max(0, 3600 - (now - usage["window_start"]))
        
        return {
            "tokens_used": usage["tokens"],
            "tokens_limit": self.max_tokens_per_hour,
            "tokens_remaining": max(0, self.max_tokens_per_hour - usage["tokens"]),
            "cost_used": usage["cost"],
            "cost_limit": self.max_cost_per_hour,
            "cost_remaining": max(0, self.max_cost_per_hour - usage["cost"]),
            "concurrent_runs": usage["concurrent"],
            "concurrent_limit": self.max_concurrent_runs,
            "window_resets_in": int(window_remaining),
        }


# Global instances
_rate_limit_middleware: Optional[RateLimitMiddleware] = None
_agent_cost_limiter: Optional[AgentCostLimiter] = None


def get_agent_cost_limiter() -> AgentCostLimiter:
    """Get or create the agent cost limiter."""
    global _agent_cost_limiter
    if _agent_cost_limiter is None:
        _agent_cost_limiter = AgentCostLimiter()
    return _agent_cost_limiter
