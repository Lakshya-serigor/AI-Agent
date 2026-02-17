"""
Integration Tests for Agent API

Tests agent invocation and streaming responses.
"""

import pytest
from httpx import AsyncClient
from uuid import uuid4
from unittest.mock import patch, AsyncMock

from app.models.user import User
from app.models.thread import Thread


class TestAgentAPI:
    """Test /api/v1/agents endpoints"""
    
    @pytest.mark.asyncio
    async def test_list_agents(self, client: AsyncClient):
        """Should list available agents"""
        response = await client.get("/api/v1/agents")
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        
        # Should have at least the core agents
        agent_names = [a["name"] for a in data]
        assert len(agent_names) >= 1
    
    @pytest.mark.asyncio
    async def test_get_agent_info(self, client: AsyncClient):
        """Should get info about specific agent"""
        response = await client.get("/api/v1/agents/assistant")
        
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "assistant"
        assert "capabilities" in data
        assert "description" in data
    
    @pytest.mark.asyncio
    async def test_get_unknown_agent(self, client: AsyncClient):
        """Should return 404 for unknown agent"""
        response = await client.get("/api/v1/agents/nonexistent")
        
        assert response.status_code == 404
    
    @pytest.mark.asyncio
    async def test_invoke_agent(
        self,
        client: AsyncClient,
        test_thread: Thread
    ):
        """Should invoke agent and get response"""
        with patch('app.agents.orchestrator.AgentOrchestrator.execute', new_callable=AsyncMock) as mock_execute:
            mock_execute.return_value = {
                "response": "Hello! I'm here to help.",
                "agent": "assistant",
                "tokens_used": 100
            }
            
            response = await client.post(
                f"/api/v1/threads/{test_thread.id}/agents/invoke",
                json={
                    "message": "Hello, agent!"
                }
            )
            
            assert response.status_code == 200
            data = response.json()
            assert "response" in data
    
    @pytest.mark.asyncio
    async def test_invoke_specific_agent(
        self,
        client: AsyncClient,
        test_thread: Thread
    ):
        """Should invoke a specific agent"""
        with patch('app.agents.orchestrator.AgentOrchestrator.execute', new_callable=AsyncMock) as mock_execute:
            mock_execute.return_value = {
                "response": "Here's the code...",
                "agent": "engineer",
                "tokens_used": 200
            }
            
            response = await client.post(
                f"/api/v1/threads/{test_thread.id}/agents/invoke",
                json={
                    "message": "Write a Python function",
                    "agent": "engineer"
                }
            )
            
            assert response.status_code == 200
    
    @pytest.mark.asyncio
    async def test_invoke_agent_creates_message(
        self,
        client: AsyncClient,
        test_thread: Thread
    ):
        """Agent invocation should create messages in thread"""
        with patch('app.agents.orchestrator.AgentOrchestrator.execute', new_callable=AsyncMock) as mock_execute:
            mock_execute.return_value = {
                "response": "Agent response",
                "agent": "assistant",
                "tokens_used": 50
            }
            
            # Invoke agent
            await client.post(
                f"/api/v1/threads/{test_thread.id}/agents/invoke",
                json={
                    "message": "Test message"
                }
            )
            
            # Check messages in thread
            messages_response = await client.get(
                f"/api/v1/threads/{test_thread.id}/messages"
            )
            
            assert messages_response.status_code == 200
            messages = messages_response.json()
            
            # Should have at least the user message
            assert len(messages) >= 1


class TestAgentStreaming:
    """Test agent streaming responses"""
    
    @pytest.mark.asyncio
    async def test_stream_agent_response(
        self,
        client: AsyncClient,
        test_thread: Thread
    ):
        """Should stream agent response"""
        # Note: Testing SSE/streaming requires different approach
        # This tests the endpoint exists and accepts stream parameter
        with patch('app.agents.orchestrator.AgentOrchestrator.stream', new_callable=AsyncMock) as mock_stream:
            async def mock_generator():
                for chunk in ["Hello", " ", "world"]:
                    yield chunk
            
            mock_stream.return_value = mock_generator()
            
            response = await client.post(
                f"/api/v1/threads/{test_thread.id}/agents/invoke",
                json={
                    "message": "Test",
                    "stream": True
                }
            )
            
            # Streaming endpoints may return 200 or different content type
            assert response.status_code in [200, 201]


class TestAgentRateLimiting:
    """Test agent rate limiting"""
    
    @pytest.mark.asyncio
    async def test_rate_limit_exceeded(
        self,
        client: AsyncClient,
        test_thread: Thread
    ):
        """Should return 429 when rate limited"""
        with patch('app.core.rate_limit.AgentCostLimiter.check_agent_limit', new_callable=AsyncMock) as mock_limit:
            from app.core.rate_limit import RateLimitExceeded
            mock_limit.side_effect = RateLimitExceeded("Rate limit exceeded", retry_after=60)
            
            response = await client.post(
                f"/api/v1/threads/{test_thread.id}/agents/invoke",
                json={
                    "message": "Test"
                }
            )
            
            assert response.status_code == 429
            assert "Retry-After" in response.headers or "retry" in response.text.lower()


class TestAgentRuns:
    """Test agent run history"""
    
    @pytest.mark.asyncio
    async def test_list_agent_runs(
        self,
        client: AsyncClient,
        test_thread: Thread
    ):
        """Should list agent runs for thread"""
        response = await client.get(
            f"/api/v1/threads/{test_thread.id}/agents/runs"
        )
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
    
    @pytest.mark.asyncio
    async def test_get_agent_run(
        self,
        client: AsyncClient,
        test_thread: Thread,
        db_session
    ):
        """Should get specific agent run"""
        from app.models.agent import AgentRun
        
        # Create a run
        run = AgentRun(
            id=uuid4(),
            thread_id=test_thread.id,
            agent_type="assistant",
            status="completed",
            input_tokens=100,
            output_tokens=50
        )
        db_session.add(run)
        await db_session.commit()
        
        response = await client.get(
            f"/api/v1/threads/{test_thread.id}/agents/runs/{run.id}"
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == str(run.id)
        assert data["agent_type"] == "assistant"


class TestAgentPermissions:
    """Test agent permission enforcement"""
    
    @pytest.mark.asyncio
    async def test_viewer_cannot_invoke_agent(
        self,
        client: AsyncClient,
        test_thread: Thread,
        test_user_2: User,
        db_session
    ):
        """Viewer should not be able to invoke agents"""
        from app.models.thread import ThreadMember
        
        # Add user as viewer
        member = ThreadMember(
            thread_id=test_thread.id,
            user_id=test_user_2.id,
            role="viewer"
        )
        db_session.add(member)
        await db_session.commit()
        
        # Note: This test assumes auth is enabled and request is made as viewer
        # With auth disabled, this would need different setup
        pass  # Placeholder for when auth is enabled
