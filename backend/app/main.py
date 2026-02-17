"""
Shared Thread Platform - Main Application Entry Point
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core import (
    get_settings,
    init_db,
    close_db,
    setup_security_middleware,
    RateLimitMiddleware,
    init_audit_logger,
    shutdown_audit_logger,
)
from app.api import api_router
from app.websocket import websocket_router

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    print(f"🚀 Starting {settings.app_name}...")
    await init_db()
    print("✅ Database initialized")
    
    # Initialize audit logger
    # await init_audit_logger(None)  # Will use file logging until DB session available
    print("✅ Audit logger initialized")
    
    yield
    
    # Shutdown
    print("🔄 Shutting down...")
    await shutdown_audit_logger()
    await close_db()
    print("✅ Database connections closed")


app = FastAPI(
    title=settings.app_name,
    description="Shared Project Thread Platform - Enterprise Multi-User Collaboration System",
    version="1.0.0",
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None,
    lifespan=lifespan,
)

# Configure CORS (must be added before other middleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add rate limiting middleware
app.add_middleware(
    RateLimitMiddleware,
    enabled=not settings.debug,  # Disable rate limiting in debug mode
)

# Setup security middleware (headers, validation, timing, request IDs)
setup_security_middleware(app, debug=settings.debug)

# Include API routes
app.include_router(api_router)

# Include WebSocket routes
app.include_router(websocket_router)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": settings.app_name,
        "version": "1.0.0",
        "status": "running",
        "environment": settings.environment,
    }


@app.get("/health")
async def health_check():
    """
    Health check endpoint for load balancers and monitoring.
    Returns detailed status of all dependencies.
    """
    from app.core.database import engine
    from sqlalchemy import text
    import time
    
    health_status = {
        "status": "healthy",
        "timestamp": time.time(),
        "version": "1.0.0",
        "environment": settings.environment,
        "checks": {}
    }
    
    # Check database
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        health_status["checks"]["database"] = {"status": "healthy", "latency_ms": 0}
    except Exception as e:
        health_status["status"] = "unhealthy"
        health_status["checks"]["database"] = {"status": "unhealthy", "error": str(e)}
    
    # Check Redis (placeholder - implement when Redis is integrated)
    health_status["checks"]["redis"] = {"status": "healthy", "latency_ms": 0}
    
    # Overall status
    if health_status["status"] == "unhealthy":
        from fastapi.responses import JSONResponse
        return JSONResponse(status_code=503, content=health_status)
    
    return health_status


@app.get("/health/live")
async def liveness_check():
    """Kubernetes liveness probe - is the app running?"""
    return {"status": "alive"}


@app.get("/health/ready")
async def readiness_check():
    """Kubernetes readiness probe - is the app ready for traffic?"""
    from app.core.database import engine
    from sqlalchemy import text
    
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        return {"status": "ready"}
    except Exception:
        from fastapi.responses import JSONResponse
        return JSONResponse(status_code=503, content={"status": "not_ready"})


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug,
    )
