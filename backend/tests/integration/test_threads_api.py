"""
Integration Tests for Threads API

Tests thread CRUD operations through the API endpoints.
"""

import pytest
from httpx import AsyncClient
from uuid import uuid4

from app.models.user import User
from app.models.thread import Thread


class TestThreadsAPI:
    """Test /api/v1/threads endpoints"""
    
    @pytest.mark.asyncio
    async def test_create_thread(self, client: AsyncClient, test_user: User):
        """Should create a new thread"""
        response = await client.post(
            "/api/v1/threads",
            json={
                "title": "Test Thread",
                "description": "A test thread"
            }
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["title"] == "Test Thread"
        assert data["description"] == "A test thread"
        assert "id" in data
    
    @pytest.mark.asyncio
    async def test_create_thread_without_description(self, client: AsyncClient):
        """Should create thread without description"""
        response = await client.post(
            "/api/v1/threads",
            json={
                "title": "Minimal Thread"
            }
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["title"] == "Minimal Thread"
    
    @pytest.mark.asyncio
    async def test_create_thread_validates_title(self, client: AsyncClient):
        """Should validate thread title"""
        response = await client.post(
            "/api/v1/threads",
            json={
                "title": ""  # Empty title
            }
        )
        
        assert response.status_code == 422  # Validation error
    
    @pytest.mark.asyncio
    async def test_get_thread(self, client: AsyncClient, test_thread: Thread):
        """Should get thread by ID"""
        response = await client.get(f"/api/v1/threads/{test_thread.id}")
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == str(test_thread.id)
        assert data["title"] == test_thread.title
    
    @pytest.mark.asyncio
    async def test_get_thread_not_found(self, client: AsyncClient):
        """Should return 404 for non-existent thread"""
        fake_id = uuid4()
        response = await client.get(f"/api/v1/threads/{fake_id}")
        
        assert response.status_code == 404
    
    @pytest.mark.asyncio
    async def test_list_threads(self, client: AsyncClient, test_thread: Thread):
        """Should list user's threads"""
        response = await client.get("/api/v1/threads")
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        # Should include the test thread
        thread_ids = [t["id"] for t in data]
        assert str(test_thread.id) in thread_ids
    
    @pytest.mark.asyncio
    async def test_update_thread(self, client: AsyncClient, test_thread: Thread):
        """Should update thread"""
        response = await client.patch(
            f"/api/v1/threads/{test_thread.id}",
            json={
                "title": "Updated Title",
                "description": "Updated description"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "Updated Title"
        assert data["description"] == "Updated description"
    
    @pytest.mark.asyncio
    async def test_delete_thread(self, client: AsyncClient, test_thread: Thread):
        """Should soft delete thread"""
        response = await client.delete(f"/api/v1/threads/{test_thread.id}")
        
        assert response.status_code == 204
        
        # Thread should no longer be accessible
        get_response = await client.get(f"/api/v1/threads/{test_thread.id}")
        assert get_response.status_code == 404
    
    @pytest.mark.asyncio
    async def test_add_member_to_thread(
        self,
        client: AsyncClient,
        test_thread: Thread,
        test_user_2: User
    ):
        """Should add member to thread"""
        response = await client.post(
            f"/api/v1/threads/{test_thread.id}/members",
            json={
                "user_id": str(test_user_2.id),
                "role": "member"
            }
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["user_id"] == str(test_user_2.id)
        assert data["role"] == "member"
    
    @pytest.mark.asyncio
    async def test_list_thread_members(
        self,
        client: AsyncClient,
        test_thread: Thread
    ):
        """Should list thread members"""
        response = await client.get(f"/api/v1/threads/{test_thread.id}/members")
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 1  # At least the owner
    
    @pytest.mark.asyncio
    async def test_remove_member_from_thread(
        self,
        client: AsyncClient,
        test_thread: Thread,
        test_user_2: User,
        db_session
    ):
        """Should remove member from thread"""
        # First add the member
        from app.models.thread import ThreadMember
        member = ThreadMember(
            thread_id=test_thread.id,
            user_id=test_user_2.id,
            role="member"
        )
        db_session.add(member)
        await db_session.commit()
        
        # Then remove
        response = await client.delete(
            f"/api/v1/threads/{test_thread.id}/members/{test_user_2.id}"
        )
        
        assert response.status_code == 204


class TestThreadPermissions:
    """Test thread permission enforcement"""
    
    @pytest.mark.asyncio
    async def test_cannot_access_others_thread(
        self,
        client: AsyncClient,
        db_session
    ):
        """Should not access thread user is not member of"""
        # Create thread by different user
        other_user = User(
            id=uuid4(),
            email="other@example.com",
            display_name="Other User",
            hashed_password="hash",
            is_active=True
        )
        db_session.add(other_user)
        
        other_thread = Thread(
            id=uuid4(),
            title="Private Thread",
            created_by=other_user.id,
            is_active=True,
            is_public=False
        )
        db_session.add(other_thread)
        await db_session.commit()
        
        # Try to access
        response = await client.get(f"/api/v1/threads/{other_thread.id}")
        
        # Should be forbidden or not found
        assert response.status_code in [403, 404]


class TestThreadPagination:
    """Test thread list pagination"""
    
    @pytest.mark.asyncio
    async def test_pagination_limit(self, client: AsyncClient):
        """Should respect limit parameter"""
        response = await client.get("/api/v1/threads?limit=5")
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) <= 5
    
    @pytest.mark.asyncio
    async def test_pagination_offset(self, client: AsyncClient):
        """Should respect offset parameter"""
        # Get first page
        response1 = await client.get("/api/v1/threads?limit=2&offset=0")
        # Get second page
        response2 = await client.get("/api/v1/threads?limit=2&offset=2")
        
        assert response1.status_code == 200
        assert response2.status_code == 200
        
        # Pages should not overlap
        ids1 = {t["id"] for t in response1.json()}
        ids2 = {t["id"] for t in response2.json()}
        assert ids1.isdisjoint(ids2)
