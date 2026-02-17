"""
Security Middleware - Request/response security headers and protections.
"""
import time
import secrets
from typing import Optional, Callable, Dict, Set
from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
import logging

logger = logging.getLogger(__name__)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Adds security headers to all responses.
    
    Headers added:
    - X-Content-Type-Options: nosniff
    - X-Frame-Options: DENY
    - X-XSS-Protection: 1; mode=block
    - Content-Security-Policy
    - Strict-Transport-Security
    - Referrer-Policy
    - Permissions-Policy
    """
    
    def __init__(
        self,
        app,
        csp_policy: Optional[str] = None,
        hsts_max_age: int = 31536000,  # 1 year
        frame_options: str = "DENY",
        enable_hsts: bool = True,
    ):
        super().__init__(app)
        
        # Default CSP policy
        self.csp_policy = csp_policy or (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' 'unsafe-eval'; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: https:; "
            "font-src 'self' data:; "
            "connect-src 'self' wss: ws:; "
            "frame-ancestors 'none'; "
            "base-uri 'self'; "
            "form-action 'self';"
        )
        
        self.hsts_max_age = hsts_max_age
        self.frame_options = frame_options
        self.enable_hsts = enable_hsts
    
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        
        # Core security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = self.frame_options
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        
        # Content Security Policy
        response.headers["Content-Security-Policy"] = self.csp_policy
        
        # HSTS (only in production with HTTPS)
        if self.enable_hsts:
            response.headers["Strict-Transport-Security"] = (
                f"max-age={self.hsts_max_age}; includeSubDomains"
            )
        
        # Permissions Policy (disable unnecessary features)
        response.headers["Permissions-Policy"] = (
            "accelerometer=(), camera=(), geolocation=(), gyroscope=(), "
            "magnetometer=(), microphone=(), payment=(), usb=()"
        )
        
        # Remove server header if present
        if "server" in response.headers:
            del response.headers["server"]
        
        return response


class RequestValidationMiddleware(BaseHTTPMiddleware):
    """
    Validates incoming requests for common security issues.
    
    Checks:
    - Content-Type header validation
    - Request size limits
    - Path traversal attempts
    - Suspicious patterns
    """
    
    def __init__(
        self,
        app,
        max_content_length: int = 10 * 1024 * 1024,  # 10MB
        allowed_content_types: Set[str] = None,
        blocked_paths: Set[str] = None,
    ):
        super().__init__(app)
        
        self.max_content_length = max_content_length
        self.allowed_content_types = allowed_content_types or {
            "application/json",
            "application/x-www-form-urlencoded",
            "multipart/form-data",
            "text/plain",
        }
        self.blocked_paths = blocked_paths or {
            "/.env",
            "/.git",
            "/wp-admin",
            "/wp-login",
            "/phpinfo",
            "/.htaccess",
            "/web.config",
        }
    
    async def dispatch(self, request: Request, call_next):
        # Check for blocked paths
        path_lower = request.url.path.lower()
        for blocked in self.blocked_paths:
            if blocked in path_lower:
                logger.warning(f"Blocked path access attempt: {request.url.path}")
                return JSONResponse(
                    status_code=403,
                    content={"detail": "Forbidden"}
                )
        
        # Check for path traversal
        if ".." in request.url.path:
            logger.warning(f"Path traversal attempt: {request.url.path}")
            return JSONResponse(
                status_code=400,
                content={"detail": "Invalid path"}
            )
        
        # Check Content-Length
        content_length = request.headers.get("content-length")
        if content_length:
            try:
                if int(content_length) > self.max_content_length:
                    return JSONResponse(
                        status_code=413,
                        content={"detail": "Request too large"}
                    )
            except ValueError:
                return JSONResponse(
                    status_code=400,
                    content={"detail": "Invalid Content-Length"}
                )
        
        # Validate Content-Type for POST/PUT/PATCH
        if request.method in ("POST", "PUT", "PATCH"):
            content_type = request.headers.get("content-type", "")
            # Extract base content type (ignore parameters like charset)
            base_content_type = content_type.split(";")[0].strip().lower()
            
            # Allow requests without body
            if content_length and int(content_length) > 0:
                if base_content_type and base_content_type not in self.allowed_content_types:
                    # Check if it starts with any allowed type (for multipart)
                    if not any(base_content_type.startswith(ct) for ct in self.allowed_content_types):
                        logger.warning(f"Invalid content type: {content_type}")
                        return JSONResponse(
                            status_code=415,
                            content={"detail": f"Unsupported content type: {base_content_type}"}
                        )
        
        return await call_next(request)


class RequestTimingMiddleware(BaseHTTPMiddleware):
    """
    Adds request timing headers for debugging and monitoring.
    
    Also logs slow requests for performance monitoring.
    """
    
    def __init__(
        self,
        app,
        slow_request_threshold_ms: int = 1000,
        add_timing_header: bool = True,
    ):
        super().__init__(app)
        self.slow_request_threshold = slow_request_threshold_ms
        self.add_timing_header = add_timing_header
    
    async def dispatch(self, request: Request, call_next):
        start_time = time.perf_counter()
        
        response = await call_next(request)
        
        duration_ms = (time.perf_counter() - start_time) * 1000
        
        # Add timing header
        if self.add_timing_header:
            response.headers["X-Response-Time"] = f"{duration_ms:.2f}ms"
        
        # Log slow requests
        if duration_ms > self.slow_request_threshold:
            logger.warning(
                f"Slow request: {request.method} {request.url.path} "
                f"took {duration_ms:.2f}ms"
            )
        
        return response


class RequestIDMiddleware(BaseHTTPMiddleware):
    """
    Adds unique request ID for tracing and debugging.
    """
    
    def __init__(
        self,
        app,
        header_name: str = "X-Request-ID",
    ):
        super().__init__(app)
        self.header_name = header_name
    
    async def dispatch(self, request: Request, call_next):
        # Use provided request ID or generate new one
        request_id = request.headers.get(self.header_name)
        if not request_id:
            request_id = secrets.token_hex(16)
        
        # Store in request state for logging
        request.state.request_id = request_id
        
        response = await call_next(request)
        
        # Add to response headers
        response.headers[self.header_name] = request_id
        
        return response


class IPBlocklistMiddleware(BaseHTTPMiddleware):
    """
    Blocks requests from known malicious IPs.
    
    Can be configured with:
    - Static blocklist
    - Rate-limit based auto-blocking
    - Geo-blocking (requires additional setup)
    """
    
    def __init__(
        self,
        app,
        blocked_ips: Set[str] = None,
        allow_private: bool = True,
    ):
        super().__init__(app)
        self.blocked_ips = blocked_ips or set()
        self.allow_private = allow_private
        self._temp_blocks: Dict[str, float] = {}  # IP -> block_until timestamp
    
    def _get_client_ip(self, request: Request) -> str:
        """Extract client IP from request."""
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            return forwarded.split(",")[0].strip()
        return request.client.host if request.client else "unknown"
    
    def _is_private_ip(self, ip: str) -> bool:
        """Check if IP is private/local."""
        private_prefixes = (
            "10.", "172.16.", "172.17.", "172.18.", "172.19.",
            "172.20.", "172.21.", "172.22.", "172.23.", "172.24.",
            "172.25.", "172.26.", "172.27.", "172.28.", "172.29.",
            "172.30.", "172.31.", "192.168.", "127.", "::1", "localhost"
        )
        return ip.startswith(private_prefixes)
    
    def add_temporary_block(self, ip: str, duration_seconds: int = 3600):
        """Add IP to temporary blocklist."""
        self._temp_blocks[ip] = time.time() + duration_seconds
        logger.warning(f"IP {ip} temporarily blocked for {duration_seconds}s")
    
    def remove_block(self, ip: str):
        """Remove IP from blocklist."""
        self.blocked_ips.discard(ip)
        self._temp_blocks.pop(ip, None)
    
    async def dispatch(self, request: Request, call_next):
        client_ip = self._get_client_ip(request)
        
        # Allow private IPs in development
        if self.allow_private and self._is_private_ip(client_ip):
            return await call_next(request)
        
        # Check permanent blocklist
        if client_ip in self.blocked_ips:
            logger.warning(f"Blocked request from blacklisted IP: {client_ip}")
            return JSONResponse(
                status_code=403,
                content={"detail": "Access denied"}
            )
        
        # Check temporary blocks
        if client_ip in self._temp_blocks:
            if time.time() < self._temp_blocks[client_ip]:
                logger.warning(f"Blocked request from temp-blocked IP: {client_ip}")
                return JSONResponse(
                    status_code=403,
                    content={"detail": "Temporarily blocked"}
                )
            else:
                # Block expired
                del self._temp_blocks[client_ip]
        
        return await call_next(request)


def setup_security_middleware(app, debug: bool = False):
    """
    Configure all security middleware for the application.
    
    Args:
        app: FastAPI application
        debug: Whether running in debug mode (relaxes some restrictions)
    """
    # Order matters - add in reverse order of execution
    
    # Request ID (first to execute, adds ID for all subsequent logging)
    app.add_middleware(RequestIDMiddleware)
    
    # Timing (track request duration)
    app.add_middleware(
        RequestTimingMiddleware,
        slow_request_threshold_ms=2000 if debug else 1000,
    )
    
    # Request validation (block bad requests early)
    app.add_middleware(
        RequestValidationMiddleware,
        max_content_length=50 * 1024 * 1024 if debug else 10 * 1024 * 1024,  # 50MB debug, 10MB prod
    )
    
    # Security headers (add to all responses)
    app.add_middleware(
        SecurityHeadersMiddleware,
        enable_hsts=not debug,  # Disable HSTS in development
    )
    
    # IP blocklist (can be configured with actual blocked IPs)
    app.add_middleware(
        IPBlocklistMiddleware,
        allow_private=debug,
    )
    
    logger.info("Security middleware configured")
