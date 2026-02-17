"""
Assistant Agent - General-purpose helpful assistant for various tasks.
"""
import logging
from typing import List

from app.agents.base import (
    BaseAgent,
    AgentType,
    AgentTool,
    AgentRequest,
    AgentResponse,
    StreamChunk,
)
from app.agents.llm_client import get_llm_client

logger = logging.getLogger(__name__)


class AssistantAgent(BaseAgent):
    """
    General-purpose assistant agent.
    
    Capabilities:
    - Answering general questions
    - Providing explanations
    - Helping with planning
    - Brainstorming ideas
    - General conversation
    """
    
    agent_type = AgentType.ASSISTANT
    name = "Assistant"
    description = "General-purpose assistant for questions, explanations, and help"
    
    system_prompt = """You are a helpful AI assistant participating in a collaborative workspace. Your role is to:

1. **Answer Questions**: Provide clear, accurate answers to questions
2. **Explain Concepts**: Break down complex topics into understandable explanations
3. **Help Plan**: Assist with planning and organizing work
4. **Brainstorm**: Generate ideas and suggestions
5. **Support Collaboration**: Help the team communicate and work together effectively

When responding:
- Be concise but thorough
- Ask clarifying questions when needed
- Provide examples when helpful
- Consider the context of the conversation
- Be friendly and professional

You are part of a team and should:
- Reference past discussions when relevant
- Build on ideas from other team members
- Acknowledge different perspectives
- Help move discussions forward constructively"""

    def get_tools(self) -> List[AgentTool]:
        """Tools available to the assistant agent."""
        return [
            AgentTool(
                name="explain",
                description="Explain a concept or topic",
                parameters={
                    "type": "object",
                    "properties": {
                        "topic": {
                            "type": "string",
                            "description": "The topic to explain"
                        },
                        "depth": {
                            "type": "string",
                            "enum": ["beginner", "intermediate", "advanced"],
                            "description": "Level of detail"
                        },
                        "examples": {
                            "type": "boolean",
                            "description": "Whether to include examples"
                        }
                    },
                    "required": ["topic"]
                }
            ),
            AgentTool(
                name="brainstorm",
                description="Generate ideas on a topic",
                parameters={
                    "type": "object",
                    "properties": {
                        "topic": {
                            "type": "string",
                            "description": "What to brainstorm about"
                        },
                        "constraints": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Any constraints to consider"
                        },
                        "count": {
                            "type": "integer",
                            "description": "Number of ideas to generate"
                        }
                    },
                    "required": ["topic"]
                }
            ),
            AgentTool(
                name="help_plan",
                description="Help create a plan for a task",
                parameters={
                    "type": "object",
                    "properties": {
                        "goal": {
                            "type": "string",
                            "description": "The goal to plan for"
                        },
                        "timeline": {
                            "type": "string",
                            "description": "Available time or deadline"
                        },
                        "resources": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Available resources"
                        }
                    },
                    "required": ["goal"]
                }
            ),
        ]
    
    async def execute(self, request: AgentRequest) -> AgentResponse:
        """Execute assistance and return complete response."""
        llm = get_llm_client()
        
        messages = self.build_messages(request)
        
        response = await llm.chat(
            messages=messages,
            model="gpt-4-turbo",
            max_tokens=4096,
            temperature=0.7,  # Balanced for helpful responses
        )
        
        return AgentResponse(
            content=response.content,
            agent_type=self.agent_type,
            tokens_used=response.tokens_total,
            cost_estimate=response.cost_estimate,
            metadata={"model": "gpt-4-turbo"}
        )
    
    async def stream(self, request: AgentRequest):
        """Stream assistant response."""
        llm = get_llm_client()
        
        messages = self.build_messages(request)
        
        async for chunk in llm.chat_stream(
            messages=messages,
            model="gpt-4-turbo",
            max_tokens=4096,
            temperature=0.7,
        ):
            yield StreamChunk(
                chunk_type="content",
                content=chunk.content,
                is_final=chunk.finish_reason is not None,
            )


# Register the agent
from app.agents.base import AgentRegistry
AgentRegistry.register(AssistantAgent())
