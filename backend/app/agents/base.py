"""
Base Agent class and Agent Registry.
All AI agents inherit from BaseAgent.
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional, AsyncIterator
from dataclasses import dataclass, field
from enum import Enum
from uuid import UUID
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class AgentType(str, Enum):
    """Available agent types."""
    ANALYZER = "analyzer"
    ENGINEER = "engineer"
    RESEARCHER = "researcher"
    ASSISTANT = "assistant"


@dataclass
class AgentTool:
    """Definition of a tool an agent can use."""
    name: str
    description: str
    parameters: Dict[str, Any]
    required: List[str] = field(default_factory=list)


@dataclass
class ThreadContext:
    """Context gathered from a thread for agent execution."""
    thread_id: UUID
    thread_name: str
    thread_description: Optional[str]
    
    # Recent messages (chronological)
    recent_messages: List[Dict[str, Any]] = field(default_factory=list)
    
    # Semantically relevant messages
    relevant_messages: List[Dict[str, Any]] = field(default_factory=list)
    
    # Thread members
    members: List[Dict[str, Any]] = field(default_factory=list)
    
    # Previous agent runs in this thread
    previous_agent_runs: List[Dict[str, Any]] = field(default_factory=list)
    
    # Codebase snippets (if available)
    code_snippets: List[Dict[str, Any]] = field(default_factory=list)
    
    # Additional metadata
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentRequest:
    """Request to execute an agent."""
    thread_id: UUID
    user_email: str
    user_query: str
    agent_type: AgentType
    
    # Optional parameters
    context_window_size: int = 50
    include_codebase: bool = False
    stream: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentResponse:
    """Response from agent execution."""
    agent_run_id: UUID
    agent_type: AgentType
    content: str
    
    # Execution metadata
    tokens_used: int = 0
    cost_estimate: float = 0.0
    execution_time_ms: float = 0.0
    
    # Artifacts generated
    artifacts: List[Dict[str, Any]] = field(default_factory=list)
    
    # Tool calls made
    tool_calls: List[Dict[str, Any]] = field(default_factory=list)
    
    # Error if any
    error: Optional[str] = None


@dataclass
class StreamChunk:
    """A chunk of streamed agent response."""
    content: str
    chunk_type: str = "text"  # text, tool_call, artifact, done
    metadata: Dict[str, Any] = field(default_factory=dict)


class BaseAgent(ABC):
    """
    Base class for all AI agents.
    
    Agents are specialized AI assistants that can:
    - Read thread context (messages, artifacts, previous runs)
    - Execute LLM calls with specialized prompts
    - Use tools (search, code generation, etc.)
    - Stream responses back to the thread
    """
    
    # Agent identification
    name: str = "base_agent"
    description: str = "Base agent class"
    agent_type: AgentType = AgentType.ASSISTANT
    
    # LLM configuration
    model: str = "gpt-4-turbo"
    max_tokens: int = 4096
    temperature: float = 0.7
    
    # Context configuration
    max_context_messages: int = 50
    include_codebase_by_default: bool = False
    
    # System prompt (override in subclasses)
    system_prompt: str = """You are a helpful AI assistant."""
    
    # Available tools (override in subclasses)
    tools: List[AgentTool] = []
    
    def __init__(self):
        self.logger = logging.getLogger(f"agent.{self.name}")
    
    @abstractmethod
    async def execute(
        self,
        request: AgentRequest,
        context: ThreadContext
    ) -> AgentResponse:
        """
        Execute the agent with the given request and context.
        
        Args:
            request: The agent execution request
            context: Thread context gathered for this execution
            
        Returns:
            AgentResponse with the result
        """
        pass
    
    @abstractmethod
    async def stream(
        self,
        request: AgentRequest,
        context: ThreadContext
    ) -> AsyncIterator[StreamChunk]:
        """
        Execute the agent and stream the response.
        
        Args:
            request: The agent execution request
            context: Thread context gathered for this execution
            
        Yields:
            StreamChunk objects as the response is generated
        """
        pass
    
    def build_messages(
        self,
        request: AgentRequest,
        context: ThreadContext
    ) -> List[Dict[str, str]]:
        """
        Build the message array for the LLM call.
        
        Returns:
            List of message dicts with role and content
        """
        messages = []
        
        # System message
        system_content = self._build_system_message(context)
        messages.append({"role": "system", "content": system_content})
        
        # Context messages
        context_content = self._build_context_message(context)
        if context_content:
            messages.append({"role": "user", "content": context_content})
            messages.append({"role": "assistant", "content": "I understand the context. How can I help?"})
        
        # User's request
        messages.append({"role": "user", "content": request.user_query})
        
        return messages
    
    def _build_system_message(self, context: ThreadContext) -> str:
        """Build the system message with agent personality and instructions."""
        system = self.system_prompt
        
        # Add thread context
        system += f"\n\n## Current Thread\n"
        system += f"- Thread: {context.thread_name}\n"
        if context.thread_description:
            system += f"- Description: {context.thread_description}\n"
        
        # Add member context
        if context.members:
            member_list = ", ".join(m.get("user_email", "unknown") for m in context.members[:5])
            system += f"- Team members: {member_list}\n"
        
        return system
    
    def _build_context_message(self, context: ThreadContext) -> str:
        """Build a context message with recent and relevant messages."""
        parts = []
        
        # Recent messages
        if context.recent_messages:
            parts.append("## Recent Discussion")
            for msg in context.recent_messages[-10:]:
                author = msg.get("author_id", "unknown")
                content = msg.get("content", "")[:500]
                parts.append(f"**{author}**: {content}")
        
        # Relevant messages from search
        if context.relevant_messages:
            parts.append("\n## Relevant Past Messages")
            for msg in context.relevant_messages[:5]:
                author = msg.get("author_id", "unknown")
                content = msg.get("content", "")[:300]
                parts.append(f"**{author}**: {content}")
        
        # Code snippets
        if context.code_snippets:
            parts.append("\n## Relevant Code")
            for snippet in context.code_snippets[:3]:
                file_path = snippet.get("file_path", "unknown")
                content = snippet.get("content", "")[:500]
                parts.append(f"```\n# {file_path}\n{content}\n```")
        
        return "\n".join(parts) if parts else ""
    
    def get_tool_definitions(self) -> List[Dict[str, Any]]:
        """Get OpenAI-compatible tool definitions."""
        return [
            {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": {
                        "type": "object",
                        "properties": tool.parameters,
                        "required": tool.required
                    }
                }
            }
            for tool in self.tools
        ]


class AgentRegistry:
    """
    Registry for managing available agents.
    Agents register themselves and can be retrieved by type.
    """
    
    _agents: Dict[AgentType, BaseAgent] = {}
    
    @classmethod
    def register(cls, agent: BaseAgent):
        """Register an agent instance."""
        cls._agents[agent.agent_type] = agent
        logger.info(f"Registered agent: {agent.name} ({agent.agent_type.value})")
    
    @classmethod
    def get(cls, agent_type: AgentType) -> Optional[BaseAgent]:
        """Get an agent by type."""
        return cls._agents.get(agent_type)
    
    @classmethod
    def get_all(cls) -> Dict[AgentType, BaseAgent]:
        """Get all registered agents."""
        return cls._agents.copy()
    
    @classmethod
    def list_agents(cls) -> List[Dict[str, Any]]:
        """List all available agents with their info."""
        return [
            {
                "type": agent.agent_type.value,
                "name": agent.name,
                "description": agent.description,
                "model": agent.model,
            }
            for agent in cls._agents.values()
        ]
