"""
Integration Tests for Search API

Tests keyword, semantic, and hybrid search functionality.
"""

import pytest
from httpx import AsyncClient
from uuid import uuid4

from app.models.user import User
from app.models.thread import Thread
from app.models.message import Message


class TestSearchAPI:
    """Test /api/v1/search endpoints"""
    
    @pytest.mark.asyncio
    async def test_keyword_search(
        self,
        client: AsyncClient,
        test_thread_with_messages: Thread
    ):
        """Should perform keyword search"""
        response = await client.get(
            "/api/v1/search",
            params={
                "q": "test message",
                "type": "keyword"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "results" in data
    
    @pytest.mark.asyncio
    async def test_semantic_search(
        self,
        client: AsyncClient,
        test_thread_with_messages: Thread
    ):
        """Should perform semantic search"""
        response = await client.get(
            "/api/v1/search",
            params={
                "q": "test message",
                "type": "semantic"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "results" in data
    
    @pytest.mark.asyncio
    async def test_hybrid_search(
        self,
        client: AsyncClient,
        test_thread_with_messages: Thread
    ):
        """Should perform hybrid search"""
        response = await client.get(
            "/api/v1/search",
            params={
                "q": "test message",
                "type": "hybrid"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "results" in data
    
    @pytest.mark.asyncio
    async def test_search_with_thread_filter(
        self,
        client: AsyncClient,
        test_thread_with_messages: Thread
    ):
        """Should filter search by thread"""
        response = await client.get(
            "/api/v1/search",
            params={
                "q": "test",
                "thread_id": str(test_thread_with_messages.id)
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # All results should be from the specified thread
        for result in data.get("results", []):
            assert result.get("thread_id") == str(test_thread_with_messages.id)
    
    @pytest.mark.asyncio
    async def test_search_with_limit(
        self,
        client: AsyncClient
    ):
        """Should respect limit parameter"""
        response = await client.get(
            "/api/v1/search",
            params={
                "q": "test",
                "limit": 5
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert len(data.get("results", [])) <= 5
    
    @pytest.mark.asyncio
    async def test_search_empty_query(
        self,
        client: AsyncClient
    ):
        """Should handle empty query"""
        response = await client.get(
            "/api/v1/search",
            params={
                "q": ""
            }
        )
        
        # Should return 400 or empty results
        assert response.status_code in [200, 400, 422]
    
    @pytest.mark.asyncio
    async def test_search_results_structure(
        self,
        client: AsyncClient,
        test_thread_with_messages: Thread
    ):
        """Should return properly structured results"""
        response = await client.get(
            "/api/v1/search",
            params={
                "q": "test"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Check structure
        assert "results" in data
        
        for result in data.get("results", []):
            # Each result should have these fields
            assert "id" in result or "message_id" in result
            assert "content" in result or "snippet" in result
            assert "score" in result or "relevance" in result


class TestSearchScoping:
    """Test search scope and access control"""
    
    @pytest.mark.asyncio
    async def test_search_respects_membership(
        self,
        client: AsyncClient,
        db_session
    ):
        """Should only return results from threads user has access to"""
        # Create a private thread with a message
        other_user = User(
            id=uuid4(),
            email="other@test.com",
            display_name="Other",
            hashed_password="hash",
            is_active=True
        )
        db_session.add(other_user)
        
        private_thread = Thread(
            id=uuid4(),
            title="Private",
            created_by=other_user.id,
            is_active=True,
            is_public=False
        )
        db_session.add(private_thread)
        
        private_message = Message(
            id=uuid4(),
            thread_id=private_thread.id,
            sender_id=other_user.id,
            sender_type="human",
            content="secret message unique123xyz",
            message_type="text"
        )
        db_session.add(private_message)
        await db_session.commit()
        
        # Search for the unique content
        response = await client.get(
            "/api/v1/search",
            params={
                "q": "unique123xyz"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Should not find the private message
        results = data.get("results", [])
        for result in results:
            assert result.get("thread_id") != str(private_thread.id)


class TestSearchPerformance:
    """Test search performance characteristics"""
    
    @pytest.mark.asyncio
    async def test_search_returns_quickly(
        self,
        client: AsyncClient
    ):
        """Search should return within reasonable time"""
        import time
        
        start = time.time()
        response = await client.get(
            "/api/v1/search",
            params={
                "q": "test query"
            }
        )
        elapsed = time.time() - start
        
        assert response.status_code == 200
        # Should respond within 5 seconds even without optimization
        assert elapsed < 5.0
