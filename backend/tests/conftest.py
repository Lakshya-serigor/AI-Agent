"""
Pytest Configuration and Fixtures

This module provides shared fixtures for all tests in the Shared Thread Platform.
"""

import asyncio
import os
from typing import AsyncGenerator, Generator
from uuid import uuid4

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import NullPool

# Set test environment before importing app modules
os.environ["ENVIRONMENT"] = "test"
os.environ["DATABASE_URL"] = "postgresql+asyncpg://postgres:postgres@localhost:5432/thread_platform_test"
os.environ["REDIS_URL"] = "redis://localhost:6379/1"
os.environ["AUTH_ENABLED"] = "false"

from app.main import app
from app.core.database import Base, get_db
from app.models.user import User
from app.models.thread import Thread, ThreadMember
from app.models.message import Message


# ============================================================================
# Event Loop Configuration
# ============================================================================

@pytest.fixture(scope="session")
def event_loop() -> Generator:
    """Create event loop for async tests"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


# ============================================================================
# Database Fixtures
# ============================================================================

# Test database URL
TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://postgres:postgres@localhost:5432/thread_platform_test"
)

# Create test engine
test_engine = create_async_engine(
    TEST_DATABASE_URL,
    poolclass=NullPool,  # Disable pooling for tests
    echo=False
)

# Create test session factory
TestSessionLocal = async_sessionmaker(
    bind=test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False
)


@pytest_asyncio.fixture(scope="function")
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Create a fresh database session for each test.
    
    Creates all tables before the test and drops them after.
    """
    # Create tables
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    # Create session
    async with TestSessionLocal() as session:
        yield session
        await session.rollback()
    
    # Drop tables after test
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture(scope="function")
async def db(db_session: AsyncSession) -> AsyncGenerator[AsyncSession, None]:
    """Alias for db_session fixture"""
    yield db_session


# ============================================================================
# HTTP Client Fixtures
# ============================================================================

@pytest_asyncio.fixture(scope="function")
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """
    Create an async HTTP client for testing API endpoints.
    
    Overrides the database dependency to use the test session.
    """
    # Override database dependency
    async def override_get_db():
        yield db_session
    
    app.dependency_overrides[get_db] = override_get_db
    
    # Create client
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    
    # Clear overrides
    app.dependency_overrides.clear()


@pytest_asyncio.fixture(scope="function")
async def authenticated_client(
    client: AsyncClient,
    test_user: User
) -> AsyncGenerator[AsyncClient, None]:
    """
    Create an authenticated client with a test user's token.
    
    Note: When AUTH_ENABLED=false, all requests use the mock user.
    """
    # In test mode with auth disabled, client already has access
    yield client


# ============================================================================
# User Fixtures
# ============================================================================

@pytest_asyncio.fixture(scope="function")
async def test_user(db_session: AsyncSession) -> User:
    """Create a test user"""
    user = User(
        id=uuid4(),
        email="testuser@example.com",
        display_name="Test User",
        hashed_password="hashed_password_here",
        is_active=True
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture(scope="function")
async def test_user_2(db_session: AsyncSession) -> User:
    """Create a second test user"""
    user = User(
        id=uuid4(),
        email="testuser2@example.com",
        display_name="Test User 2",
        hashed_password="hashed_password_here",
        is_active=True
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture(scope="function")
async def admin_user(db_session: AsyncSession) -> User:
    """Create an admin test user"""
    user = User(
        id=uuid4(),
        email="admin@example.com",
        display_name="Admin User",
        hashed_password="hashed_password_here",
        is_active=True
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


# ============================================================================
# Thread Fixtures
# ============================================================================

@pytest_asyncio.fixture(scope="function")
async def test_thread(db_session: AsyncSession, test_user: User) -> Thread:
    """Create a test thread owned by test_user"""
    thread = Thread(
        id=uuid4(),
        title="Test Thread",
        description="A test thread for unit tests",
        created_by=test_user.id,
        is_active=True
    )
    db_session.add(thread)
    
    # Add owner as member
    member = ThreadMember(
        thread_id=thread.id,
        user_id=test_user.id,
        role="owner"
    )
    db_session.add(member)
    
    await db_session.commit()
    await db_session.refresh(thread)
    return thread


@pytest_asyncio.fixture(scope="function")
async def test_thread_with_messages(
    db_session: AsyncSession,
    test_thread: Thread,
    test_user: User
) -> Thread:
    """Create a test thread with multiple messages"""
    messages = [
        Message(
            id=uuid4(),
            thread_id=test_thread.id,
            sender_id=test_user.id,
            sender_type="human",
            content=f"Test message {i}",
            message_type="text"
        )
        for i in range(5)
    ]
    
    for msg in messages:
        db_session.add(msg)
    
    await db_session.commit()
    await db_session.refresh(test_thread)
    return test_thread


# ============================================================================
# Message Fixtures
# ============================================================================

@pytest_asyncio.fixture(scope="function")
async def test_message(
    db_session: AsyncSession,
    test_thread: Thread,
    test_user: User
) -> Message:
    """Create a test message"""
    message = Message(
        id=uuid4(),
        thread_id=test_thread.id,
        sender_id=test_user.id,
        sender_type="human",
        content="This is a test message",
        message_type="text"
    )
    db_session.add(message)
    await db_session.commit()
    await db_session.refresh(message)
    return message


# ============================================================================
# Mock Fixtures
# ============================================================================

@pytest.fixture
def mock_openai_response():
    """Mock OpenAI API response"""
    return {
        "id": "chatcmpl-test123",
        "object": "chat.completion",
        "created": 1234567890,
        "model": "gpt-4-turbo-preview",
        "choices": [
            {
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": "This is a mock response from the AI assistant."
                },
                "finish_reason": "stop"
            }
        ],
        "usage": {
            "prompt_tokens": 100,
            "completion_tokens": 50,
            "total_tokens": 150
        }
    }


@pytest.fixture
def mock_embedding():
    """Mock embedding vector"""
    import random
    return [random.random() for _ in range(1536)]


# ============================================================================
# Utility Functions
# ============================================================================

def assert_datetime_recent(dt, seconds=60):
    """Assert that a datetime is within the last N seconds"""
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc)
    diff = abs((now - dt).total_seconds())
    assert diff < seconds, f"Datetime {dt} is not within {seconds} seconds of now"
