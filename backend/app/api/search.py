"""
Search API Routes.
"""
from typing import Optional
from uuid import UUID
from datetime import datetime
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import get_db
from app.services import SearchService, SearchType, ThreadService

router = APIRouter(prefix="/search", tags=["search"])

# Mock user for development
MOCK_USER_EMAIL = "dev@serigor.com"


class SearchResultItem(BaseModel):
    """Search result item response."""
    id: UUID
    thread_id: UUID
    content: str
    author_id: str
    author_type: str
    created_at: datetime
    score: float
    highlight: Optional[str] = None
    match_type: str


class SearchResultsResponse(BaseModel):
    """Search results response."""
    results: list[SearchResultItem]
    total: int
    query: str
    search_type: str
    took_ms: float


class ThreadSearchResultItem(BaseModel):
    """Thread search result item."""
    id: UUID
    name: str
    description: Optional[str]
    status: str
    created_by: str
    created_at: datetime
    score: float


class ThreadSearchResponse(BaseModel):
    """Thread search response."""
    results: list[ThreadSearchResultItem]
    total: int
    query: str


def get_search_service(db: AsyncSession = Depends(get_db)) -> SearchService:
    """Dependency to get search service."""
    return SearchService(db)


def get_thread_service(db: AsyncSession = Depends(get_db)) -> ThreadService:
    """Dependency to get thread service."""
    return ThreadService(db)


@router.get("/messages", response_model=SearchResultsResponse)
async def search_messages(
    q: str = Query(..., min_length=1, description="Search query"),
    thread_id: Optional[UUID] = Query(None, description="Filter by thread"),
    search_type: SearchType = Query(SearchType.HYBRID, description="Search type"),
    limit: int = Query(20, ge=1, le=100, description="Maximum results"),
    min_score: float = Query(0.0, ge=0.0, le=1.0, description="Minimum score"),
    author: Optional[str] = Query(None, description="Filter by author email"),
    date_from: Optional[datetime] = Query(None, description="Filter messages after date"),
    date_to: Optional[datetime] = Query(None, description="Filter messages before date"),
    search_service: SearchService = Depends(get_search_service),
    thread_service: ThreadService = Depends(get_thread_service),
):
    """
    Search messages across threads.
    
    Supports three search types:
    - **keyword**: PostgreSQL full-text search (exact matches, stemming)
    - **semantic**: Vector similarity search (conceptual matches)
    - **hybrid**: Combination of both using Reciprocal Rank Fusion
    
    Examples:
    - `/search/messages?q=authentication flow` - Search across all threads
    - `/search/messages?q=bug fix&thread_id=xxx` - Search within a thread
    - `/search/messages?q=security&search_type=semantic` - Semantic search only
    """
    # Check thread access if filtering by thread
    if thread_id:
        await thread_service.check_permission(thread_id, MOCK_USER_EMAIL, "read")
    
    response = await search_service.search_messages(
        query=q,
        thread_id=thread_id,
        search_type=search_type,
        limit=limit,
        min_score=min_score,
        author_filter=author,
        date_from=date_from,
        date_to=date_to,
    )
    
    return SearchResultsResponse(
        results=[
            SearchResultItem(
                id=r.id,
                thread_id=r.thread_id,
                content=r.content,
                author_id=r.author_id,
                author_type=r.author_type,
                created_at=r.created_at,
                score=r.score,
                highlight=r.highlight,
                match_type=r.match_type,
            )
            for r in response.results
        ],
        total=response.total,
        query=response.query,
        search_type=response.search_type.value,
        took_ms=response.took_ms,
    )


@router.get("/threads", response_model=ThreadSearchResponse)
async def search_threads(
    q: str = Query(..., min_length=1, description="Search query"),
    limit: int = Query(10, ge=1, le=50, description="Maximum results"),
    status: Optional[str] = Query(None, description="Filter by status"),
    search_service: SearchService = Depends(get_search_service),
):
    """
    Search threads by name and description.
    
    Uses PostgreSQL full-text search on thread name and description fields.
    
    Examples:
    - `/search/threads?q=tax service` - Find threads about tax service
    - `/search/threads?q=authentication&status=active` - Active threads only
    """
    results = await search_service.search_threads(
        query=q,
        limit=limit,
        status_filter=status,
    )
    
    return ThreadSearchResponse(
        results=[
            ThreadSearchResultItem(
                id=thread.id,
                name=thread.name,
                description=thread.description,
                status=thread.status,
                created_by=thread.created_by,
                created_at=thread.created_at,
                score=score,
            )
            for thread, score in results
        ],
        total=len(results),
        query=q,
    )


@router.get("/messages/{message_id}/similar", response_model=SearchResultsResponse)
async def find_similar_messages(
    message_id: UUID,
    limit: int = Query(10, ge=1, le=50, description="Maximum results"),
    same_thread: bool = Query(False, description="Only search within same thread"),
    search_service: SearchService = Depends(get_search_service),
):
    """
    Find messages similar to a given message.
    
    Uses vector similarity to find conceptually related messages.
    Useful for finding related discussions or duplicate content.
    
    Examples:
    - `/search/messages/{id}/similar` - Find similar across all threads
    - `/search/messages/{id}/similar?same_thread=true` - Only in same thread
    """
    results = await search_service.get_similar_messages(
        message_id=message_id,
        limit=limit,
        same_thread_only=same_thread,
    )
    
    return SearchResultsResponse(
        results=[
            SearchResultItem(
                id=r.id,
                thread_id=r.thread_id,
                content=r.content,
                author_id=r.author_id,
                author_type=r.author_type,
                created_at=r.created_at,
                score=r.score,
                highlight=r.highlight,
                match_type=r.match_type,
            )
            for r in results
        ],
        total=len(results),
        query=f"similar to {message_id}",
        search_type="semantic",
        took_ms=0,
    )


@router.get("/threads/{thread_id}/messages", response_model=SearchResultsResponse)
async def search_thread_messages(
    thread_id: UUID,
    q: str = Query(..., min_length=1, description="Search query"),
    search_type: SearchType = Query(SearchType.HYBRID, description="Search type"),
    limit: int = Query(20, ge=1, le=100, description="Maximum results"),
    search_service: SearchService = Depends(get_search_service),
    thread_service: ThreadService = Depends(get_thread_service),
):
    """
    Search messages within a specific thread.
    
    Convenience endpoint that's equivalent to:
    `/search/messages?q=...&thread_id=...`
    
    Examples:
    - `/search/threads/{id}/messages?q=decision` - Find decisions in thread
    - `/search/threads/{id}/messages?q=API design&search_type=semantic`
    """
    # Check access
    await thread_service.check_permission(thread_id, MOCK_USER_EMAIL, "read")
    
    response = await search_service.search_messages(
        query=q,
        thread_id=thread_id,
        search_type=search_type,
        limit=limit,
    )
    
    return SearchResultsResponse(
        results=[
            SearchResultItem(
                id=r.id,
                thread_id=r.thread_id,
                content=r.content,
                author_id=r.author_id,
                author_type=r.author_type,
                created_at=r.created_at,
                score=r.score,
                highlight=r.highlight,
                match_type=r.match_type,
            )
            for r in response.results
        ],
        total=response.total,
        query=response.query,
        search_type=response.search_type.value,
        took_ms=response.took_ms,
    )
