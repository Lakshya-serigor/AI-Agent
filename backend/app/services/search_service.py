"""
Search Service - Semantic, keyword, and hybrid search for messages and threads.
"""
from typing import List, Optional, Tuple
from uuid import UUID
from datetime import datetime
from dataclasses import dataclass
from enum import Enum
from sqlalchemy import select, func, text, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession
import logging

from app.models import Message, Thread
from app.services.embedding_service import get_embedding_service, EmbeddingService

logger = logging.getLogger(__name__)


class SearchType(str, Enum):
    """Search type options."""
    KEYWORD = "keyword"
    SEMANTIC = "semantic"
    HYBRID = "hybrid"


@dataclass
class SearchResult:
    """A single search result."""
    id: UUID
    thread_id: UUID
    content: str
    author_id: str
    author_type: str
    created_at: datetime
    score: float
    highlight: Optional[str] = None
    match_type: str = "semantic"


@dataclass
class SearchResponse:
    """Search response with results and metadata."""
    results: List[SearchResult]
    total: int
    query: str
    search_type: SearchType
    took_ms: float


class SearchService:
    """
    Service for searching messages and threads.
    
    Supports:
    - Keyword search (PostgreSQL full-text search)
    - Semantic search (pgvector cosine similarity)
    - Hybrid search (combination of both with RRF)
    """
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.embedding_service = get_embedding_service()
    
    async def search_messages(
        self,
        query: str,
        thread_id: Optional[UUID] = None,
        search_type: SearchType = SearchType.HYBRID,
        limit: int = 20,
        min_score: float = 0.0,
        author_filter: Optional[str] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
    ) -> SearchResponse:
        """
        Search messages using the specified search type.
        
        Args:
            query: Search query string
            thread_id: Optional thread to search within
            search_type: Type of search (keyword, semantic, hybrid)
            limit: Maximum number of results
            min_score: Minimum score threshold
            author_filter: Filter by author email
            date_from: Filter messages after this date
            date_to: Filter messages before this date
            
        Returns:
            SearchResponse with results
        """
        import time
        start_time = time.time()
        
        results = []
        
        if search_type == SearchType.KEYWORD:
            results = await self._keyword_search(
                query, thread_id, limit * 2,
                author_filter, date_from, date_to
            )
        elif search_type == SearchType.SEMANTIC:
            results = await self._semantic_search(
                query, thread_id, limit * 2,
                author_filter, date_from, date_to
            )
        else:  # HYBRID
            results = await self._hybrid_search(
                query, thread_id, limit * 2,
                author_filter, date_from, date_to
            )
        
        # Filter by minimum score
        if min_score > 0:
            results = [r for r in results if r.score >= min_score]
        
        # Limit results
        results = results[:limit]
        
        took_ms = (time.time() - start_time) * 1000
        
        return SearchResponse(
            results=results,
            total=len(results),
            query=query,
            search_type=search_type,
            took_ms=round(took_ms, 2)
        )
    
    async def _keyword_search(
        self,
        query: str,
        thread_id: Optional[UUID],
        limit: int,
        author_filter: Optional[str],
        date_from: Optional[datetime],
        date_to: Optional[datetime],
    ) -> List[SearchResult]:
        """
        Perform keyword search using PostgreSQL full-text search.
        """
        # Build the search query using plainto_tsquery for simple queries
        # or websearch_to_tsquery for more complex queries
        search_query = text("""
            SELECT 
                m.id,
                m.thread_id,
                m.content,
                m.author_id,
                m.author_type,
                m.created_at,
                ts_rank(to_tsvector('english', m.content), plainto_tsquery('english', :query)) as score,
                ts_headline('english', m.content, plainto_tsquery('english', :query), 
                    'StartSel=<mark>, StopSel=</mark>, MaxWords=50, MinWords=20') as highlight
            FROM messages m
            WHERE m.deleted_at IS NULL
                AND to_tsvector('english', m.content) @@ plainto_tsquery('english', :query)
                AND (:thread_id IS NULL OR m.thread_id = :thread_id)
                AND (:author_filter IS NULL OR m.author_id = :author_filter)
                AND (:date_from IS NULL OR m.created_at >= :date_from)
                AND (:date_to IS NULL OR m.created_at <= :date_to)
            ORDER BY score DESC
            LIMIT :limit
        """)
        
        result = await self.db.execute(
            search_query,
            {
                "query": query,
                "thread_id": str(thread_id) if thread_id else None,
                "author_filter": author_filter,
                "date_from": date_from,
                "date_to": date_to,
                "limit": limit
            }
        )
        
        rows = result.fetchall()
        
        return [
            SearchResult(
                id=row.id,
                thread_id=row.thread_id,
                content=row.content,
                author_id=row.author_id,
                author_type=row.author_type,
                created_at=row.created_at,
                score=float(row.score) if row.score else 0.0,
                highlight=row.highlight,
                match_type="keyword"
            )
            for row in rows
        ]
    
    async def _semantic_search(
        self,
        query: str,
        thread_id: Optional[UUID],
        limit: int,
        author_filter: Optional[str],
        date_from: Optional[datetime],
        date_to: Optional[datetime],
    ) -> List[SearchResult]:
        """
        Perform semantic search using pgvector.
        """
        # Get query embedding
        query_embedding = await self.embedding_service.get_embedding(query)
        
        if not query_embedding:
            logger.warning("Failed to get query embedding, falling back to keyword search")
            return await self._keyword_search(
                query, thread_id, limit, author_filter, date_from, date_to
            )
        
        # Convert embedding to PostgreSQL vector format
        embedding_str = "[" + ",".join(str(x) for x in query_embedding) + "]"
        
        search_query = text("""
            SELECT 
                m.id,
                m.thread_id,
                m.content,
                m.author_id,
                m.author_type,
                m.created_at,
                1 - (m.embedding <=> :embedding::vector) as score
            FROM messages m
            WHERE m.deleted_at IS NULL
                AND m.embedding IS NOT NULL
                AND (:thread_id IS NULL OR m.thread_id = :thread_id)
                AND (:author_filter IS NULL OR m.author_id = :author_filter)
                AND (:date_from IS NULL OR m.created_at >= :date_from)
                AND (:date_to IS NULL OR m.created_at <= :date_to)
            ORDER BY m.embedding <=> :embedding::vector
            LIMIT :limit
        """)
        
        result = await self.db.execute(
            search_query,
            {
                "embedding": embedding_str,
                "thread_id": str(thread_id) if thread_id else None,
                "author_filter": author_filter,
                "date_from": date_from,
                "date_to": date_to,
                "limit": limit
            }
        )
        
        rows = result.fetchall()
        
        return [
            SearchResult(
                id=row.id,
                thread_id=row.thread_id,
                content=row.content,
                author_id=row.author_id,
                author_type=row.author_type,
                created_at=row.created_at,
                score=float(row.score) if row.score else 0.0,
                highlight=None,
                match_type="semantic"
            )
            for row in rows
        ]
    
    async def _hybrid_search(
        self,
        query: str,
        thread_id: Optional[UUID],
        limit: int,
        author_filter: Optional[str],
        date_from: Optional[datetime],
        date_to: Optional[datetime],
    ) -> List[SearchResult]:
        """
        Perform hybrid search combining keyword and semantic search.
        Uses Reciprocal Rank Fusion (RRF) to combine rankings.
        """
        # Run both searches in parallel
        keyword_results, semantic_results = await asyncio.gather(
            self._keyword_search(
                query, thread_id, limit, author_filter, date_from, date_to
            ),
            self._semantic_search(
                query, thread_id, limit, author_filter, date_from, date_to
            )
        )
        
        # Reciprocal Rank Fusion
        k = 60  # RRF constant
        rrf_scores = {}
        result_map = {}
        
        # Process keyword results
        for rank, result in enumerate(keyword_results):
            msg_id = str(result.id)
            rrf_scores[msg_id] = rrf_scores.get(msg_id, 0) + 1 / (k + rank + 1)
            if msg_id not in result_map:
                result_map[msg_id] = result
                result_map[msg_id].match_type = "keyword"
        
        # Process semantic results
        for rank, result in enumerate(semantic_results):
            msg_id = str(result.id)
            rrf_scores[msg_id] = rrf_scores.get(msg_id, 0) + 1 / (k + rank + 1)
            if msg_id not in result_map:
                result_map[msg_id] = result
                result_map[msg_id].match_type = "semantic"
            elif result_map[msg_id].match_type == "keyword":
                result_map[msg_id].match_type = "hybrid"
        
        # Sort by RRF score and update scores
        sorted_ids = sorted(rrf_scores.keys(), key=lambda x: rrf_scores[x], reverse=True)
        
        results = []
        for msg_id in sorted_ids[:limit]:
            result = result_map[msg_id]
            result.score = rrf_scores[msg_id]
            results.append(result)
        
        return results
    
    async def search_threads(
        self,
        query: str,
        limit: int = 10,
        status_filter: Optional[str] = None,
    ) -> List[Tuple[Thread, float]]:
        """
        Search threads by name and description.
        
        Returns list of (thread, score) tuples.
        """
        search_query = text("""
            SELECT 
                t.*,
                ts_rank(t.search_vector, plainto_tsquery('english', :query)) as score
            FROM threads t
            WHERE t.deleted_at IS NULL
                AND t.search_vector @@ plainto_tsquery('english', :query)
                AND (:status_filter IS NULL OR t.status = :status_filter)
            ORDER BY score DESC
            LIMIT :limit
        """)
        
        result = await self.db.execute(
            search_query,
            {
                "query": query,
                "status_filter": status_filter,
                "limit": limit
            }
        )
        
        rows = result.fetchall()
        
        # Convert to Thread objects
        threads_with_scores = []
        for row in rows:
            thread = Thread(
                id=row.id,
                name=row.name,
                description=row.description,
                visibility=row.visibility,
                status=row.status,
                created_by=row.created_by,
                created_at=row.created_at,
                updated_at=row.updated_at,
            )
            threads_with_scores.append((thread, float(row.score)))
        
        return threads_with_scores
    
    async def get_similar_messages(
        self,
        message_id: UUID,
        limit: int = 10,
        same_thread_only: bool = False
    ) -> List[SearchResult]:
        """
        Find messages similar to a given message.
        """
        # Get the message and its embedding
        result = await self.db.execute(
            select(Message).where(Message.id == message_id)
        )
        message = result.scalar_one_or_none()
        
        if not message or not message.embedding:
            return []
        
        # Search for similar messages
        embedding_str = "[" + ",".join(str(x) for x in message.embedding) + "]"
        
        search_query = text("""
            SELECT 
                m.id,
                m.thread_id,
                m.content,
                m.author_id,
                m.author_type,
                m.created_at,
                1 - (m.embedding <=> :embedding::vector) as score
            FROM messages m
            WHERE m.deleted_at IS NULL
                AND m.embedding IS NOT NULL
                AND m.id != :message_id
                AND (:same_thread_only = false OR m.thread_id = :thread_id)
            ORDER BY m.embedding <=> :embedding::vector
            LIMIT :limit
        """)
        
        result = await self.db.execute(
            search_query,
            {
                "embedding": embedding_str,
                "message_id": str(message_id),
                "same_thread_only": same_thread_only,
                "thread_id": str(message.thread_id),
                "limit": limit
            }
        )
        
        rows = result.fetchall()
        
        return [
            SearchResult(
                id=row.id,
                thread_id=row.thread_id,
                content=row.content,
                author_id=row.author_id,
                author_type=row.author_type,
                created_at=row.created_at,
                score=float(row.score),
                match_type="similar"
            )
            for row in rows
        ]


# Import asyncio for gather
import asyncio
