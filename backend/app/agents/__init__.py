"""
Agents Package - AI agents for the Shared Thread Platform.

This package provides a framework for AI agents that participate in threads
as first-class users, providing analysis, code generation, research, and assistance.
"""

from app.agents.base import (
    BaseAgent,
    AgentRegistry,
    AgentType,
    AgentTool,
    ThreadContext,
    AgentRequest,
    AgentResponse,
    StreamChunk,
)

from app.agents.llm_client import (
    LLMClient,
    LLMResponse,
    get_llm_client,
)

from app.agents.orchestrator import (
    AgentOrchestrator,
    get_orchestrator,
)

# Import agents to register them
from app.agents import analyzer
from app.agents import engineer
from app.agents import researcher
from app.agents import assistant

__all__ = [
    # Base classes
    "BaseAgent",
    "AgentRegistry",
    "AgentType",
    "AgentTool",
    "ThreadContext",
    "AgentRequest",
    "AgentResponse",
    "StreamChunk",
    # LLM
    "LLMClient",
    "LLMResponse",
    "get_llm_client",
    # Orchestrator
    "AgentOrchestrator",
    "get_orchestrator",
]
