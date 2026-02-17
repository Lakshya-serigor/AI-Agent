"""API routes package."""
from fastapi import APIRouter

from app.api.threads import router as threads_router
from app.api.messages import router as messages_router
from app.api.search import router as search_router
from app.api.agents import router as agents_router

api_router = APIRouter(prefix="/api/v1")

# Auth router removed for development
api_router.include_router(threads_router)
api_router.include_router(messages_router)
api_router.include_router(search_router)
api_router.include_router(agents_router)

__all__ = ["api_router"]
