"""
Unit Tests for Rate Limiting System

Tests the token bucket rate limiter and agent cost limiter.
"""

import pytest
import asyncio
from unittest.mock import AsyncMock, patch, MagicMock
from datetime import datetime

from app.core.rate_limit import (
    RateLimiter,
    AgentCostLimiter,
    RateLimitExceeded
)


class TestRateLimiter:
    """Test the RateLimiter class"""
    
    @pytest.fixture
    def mock_redis(self):
        """Create a mock Redis client"""
        redis = AsyncMock()
        redis.get = AsyncMock(return_value=None)
        redis.set = AsyncMock()
        redis.pipeline = MagicMock()
        return redis
    
    @pytest.mark.asyncio
    async def test_rate_limiter_allows_within_limit(self, mock_redis):
        """Requests within limit should be allowed"""
        limiter = RateLimiter(
            redis=mock_redis,
            max_requests=10,
            window_seconds=60
        )
        
        # Mock: no previous requests
        mock_redis.get.return_value = None
        
        # Should not raise
        await limiter.check_rate_limit("test_key")
    
    @pytest.mark.asyncio
    async def test_rate_limiter_blocks_over_limit(self, mock_redis):
        """Requests over limit should be blocked"""
        limiter = RateLimiter(
            redis=mock_redis,
            max_requests=10,
            window_seconds=60
        )
        
        # Mock: at limit
        mock_redis.get.return_value = b"10"
        
        with pytest.raises(RateLimitExceeded):
            await limiter.check_rate_limit("test_key")
    
    @pytest.mark.asyncio
    async def test_rate_limiter_increments_counter(self, mock_redis):
        """Rate limiter should increment request counter"""
        limiter = RateLimiter(
            redis=mock_redis,
            max_requests=10,
            window_seconds=60
        )
        
        mock_redis.get.return_value = b"5"
        mock_pipeline = MagicMock()
        mock_pipeline.incr = MagicMock()
        mock_pipeline.expire = MagicMock()
        mock_pipeline.execute = AsyncMock()
        mock_redis.pipeline.return_value = mock_pipeline
        
        await limiter.check_rate_limit("test_key")
        
        # Verify counter was incremented
        mock_pipeline.incr.assert_called()
    
    @pytest.mark.asyncio
    async def test_different_keys_have_separate_limits(self, mock_redis):
        """Different keys should have separate rate limits"""
        limiter = RateLimiter(
            redis=mock_redis,
            max_requests=2,
            window_seconds=60
        )
        
        # User 1 at limit
        mock_redis.get.side_effect = [b"2", b"0"]
        
        with pytest.raises(RateLimitExceeded):
            await limiter.check_rate_limit("user_1")
        
        # User 2 should still be allowed
        await limiter.check_rate_limit("user_2")


class TestAgentCostLimiter:
    """Test the AgentCostLimiter for AI API usage"""
    
    @pytest.fixture
    def mock_redis(self):
        """Create a mock Redis client"""
        redis = AsyncMock()
        redis.get = AsyncMock(return_value=None)
        redis.set = AsyncMock()
        redis.incrby = AsyncMock()
        redis.pipeline = MagicMock()
        return redis
    
    @pytest.mark.asyncio
    async def test_agent_limiter_allows_within_budget(self, mock_redis):
        """Agent calls within token budget should be allowed"""
        limiter = AgentCostLimiter(
            redis=mock_redis,
            max_tokens_per_minute=10000,
            max_requests_per_minute=60
        )
        
        mock_redis.get.return_value = None
        
        # Should not raise
        await limiter.check_agent_limit("user_123")
    
    @pytest.mark.asyncio
    async def test_agent_limiter_tracks_tokens(self, mock_redis):
        """Agent limiter should track token usage"""
        limiter = AgentCostLimiter(
            redis=mock_redis,
            max_tokens_per_minute=10000,
            max_requests_per_minute=60
        )
        
        mock_redis.get.return_value = None
        mock_pipeline = MagicMock()
        mock_pipeline.incrby = MagicMock()
        mock_pipeline.incr = MagicMock()
        mock_pipeline.expire = MagicMock()
        mock_pipeline.execute = AsyncMock()
        mock_redis.pipeline.return_value = mock_pipeline
        
        await limiter.record_usage("user_123", tokens_used=500)
        
        # Verify tokens were recorded
        mock_pipeline.incrby.assert_called()
    
    @pytest.mark.asyncio
    async def test_agent_limiter_blocks_over_token_limit(self, mock_redis):
        """Should block when over token limit"""
        limiter = AgentCostLimiter(
            redis=mock_redis,
            max_tokens_per_minute=10000,
            max_requests_per_minute=60
        )
        
        # Mock: over token limit
        mock_redis.get.side_effect = [b"10001", b"5"]  # tokens, requests
        
        with pytest.raises(RateLimitExceeded):
            await limiter.check_agent_limit("user_123")
    
    @pytest.mark.asyncio
    async def test_agent_limiter_blocks_over_request_limit(self, mock_redis):
        """Should block when over request limit"""
        limiter = AgentCostLimiter(
            redis=mock_redis,
            max_tokens_per_minute=10000,
            max_requests_per_minute=60
        )
        
        # Mock: over request limit
        mock_redis.get.side_effect = [b"5000", b"61"]  # tokens, requests
        
        with pytest.raises(RateLimitExceeded):
            await limiter.check_agent_limit("user_123")


class TestRateLimitExceeded:
    """Test RateLimitExceeded exception"""
    
    def test_exception_message(self):
        """Exception should contain useful information"""
        exc = RateLimitExceeded("Too many requests", retry_after=30)
        
        assert "Too many requests" in str(exc)
        assert exc.retry_after == 30
    
    def test_exception_default_retry(self):
        """Exception should have default retry_after"""
        exc = RateLimitExceeded("Rate limited")
        
        assert exc.retry_after is not None


class TestRateLimitKeyGeneration:
    """Test rate limit key generation strategies"""
    
    def test_per_user_key(self):
        """Test per-user rate limit key"""
        user_id = "user_123"
        endpoint = "/api/threads"
        key = f"rate_limit:{user_id}:{endpoint}"
        
        assert "user_123" in key
        assert "threads" in key
    
    def test_per_ip_key(self):
        """Test per-IP rate limit key"""
        ip_address = "192.168.1.1"
        key = f"rate_limit:ip:{ip_address}"
        
        assert ip_address in key
    
    def test_global_key(self):
        """Test global rate limit key"""
        key = "rate_limit:global:agent_calls"
        
        assert "global" in key
