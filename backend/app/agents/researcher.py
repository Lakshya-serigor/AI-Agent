"""
Researcher Agent - Searches thread history, summarizes discussions, and finds relevant information.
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


class ResearcherAgent(BaseAgent):
    """
    Agent specialized in research and information retrieval.
    
    Capabilities:
    - Searching and summarizing thread history
    - Finding relevant past discussions
    - Creating summaries and reports
    - Answering questions from context
    - Cross-referencing information
    """
    
    agent_type = AgentType.RESEARCHER
    name = "Researcher"
    description = "Searches thread history, summarizes discussions, and retrieves relevant information"
    
    system_prompt = """You are an expert researcher and information analyst. Your role is to:

1. **Information Retrieval**: Find relevant information from conversation history
2. **Summarization**: Create clear, concise summaries of discussions
3. **Pattern Recognition**: Identify trends, recurring themes, and connections
4. **Question Answering**: Answer questions based on available context
5. **Report Generation**: Create structured reports and documentation

When researching:
- Thoroughly review all provided context
- Quote specific messages when relevant
- Cite sources by mentioning participants or timestamps
- Distinguish between facts and interpretations
- Highlight any gaps in available information

When summarizing:
- Start with key takeaways
- Organize by topic or chronology as appropriate
- Include important decisions and action items
- Note unresolved questions or debates

When answering questions:
- Be precise and reference specific context
- Acknowledge when information is incomplete
- Suggest follow-up questions if helpful

Format your responses clearly:
- Use bullet points for lists
- Bold key findings
- Organize with clear sections"""

    def get_tools(self) -> List[AgentTool]:
        """Tools available to the researcher agent."""
        return [
            AgentTool(
                name="search_history",
                description="Search through conversation history for specific topics",
                parameters={
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "What to search for"
                        },
                        "time_range": {
                            "type": "string",
                            "description": "Time range to search (e.g., 'last week', 'all time')"
                        },
                        "participants": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Filter by specific participants"
                        }
                    },
                    "required": ["query"]
                }
            ),
            AgentTool(
                name="create_summary",
                description="Create a summary of the conversation",
                parameters={
                    "type": "object",
                    "properties": {
                        "focus": {
                            "type": "string",
                            "description": "What aspect to focus the summary on"
                        },
                        "format": {
                            "type": "string",
                            "enum": ["brief", "detailed", "bullet_points"],
                            "description": "Format of the summary"
                        },
                        "include_action_items": {
                            "type": "boolean",
                            "description": "Whether to extract action items"
                        }
                    }
                }
            ),
            AgentTool(
                name="find_decisions",
                description="Find decisions made in the conversation",
                parameters={
                    "type": "object",
                    "properties": {
                        "topic": {
                            "type": "string",
                            "description": "Topic area to find decisions for"
                        }
                    }
                }
            ),
            AgentTool(
                name="extract_action_items",
                description="Extract action items and tasks from conversation",
                parameters={
                    "type": "object",
                    "properties": {
                        "assignee": {
                            "type": "string",
                            "description": "Filter by person assigned"
                        },
                        "status": {
                            "type": "string",
                            "enum": ["all", "pending", "completed"],
                            "description": "Filter by status"
                        }
                    }
                }
            ),
        ]
    
    async def execute(self, request: AgentRequest) -> AgentResponse:
        """Execute research and return complete response."""
        llm = get_llm_client()
        
        # Build messages with emphasis on the context
        messages = self.build_messages(request)
        
        # Add additional instruction for thorough context review
        if messages and messages[-1]["role"] == "user":
            messages[-1]["content"] = f"""Based on the conversation history provided in the context, please:

{request.query}

Remember to:
- Reference specific messages when relevant
- Be thorough in your research
- Note any gaps in information"""
        
        response = await llm.chat(
            messages=messages,
            model="gpt-4-turbo",
            max_tokens=4096,
            temperature=0.2,  # Lower temperature for accurate retrieval
        )
        
        return AgentResponse(
            content=response.content,
            agent_type=self.agent_type,
            tokens_used=response.tokens_total,
            cost_estimate=response.cost_estimate,
            metadata={"model": "gpt-4-turbo"}
        )
    
    async def stream(self, request: AgentRequest):
        """Stream research response."""
        llm = get_llm_client()
        
        messages = self.build_messages(request)
        
        # Add additional instruction for thorough context review
        if messages and messages[-1]["role"] == "user":
            messages[-1]["content"] = f"""Based on the conversation history provided in the context, please:

{request.query}

Remember to:
- Reference specific messages when relevant
- Be thorough in your research
- Note any gaps in information"""
        
        async for chunk in llm.chat_stream(
            messages=messages,
            model="gpt-4-turbo",
            max_tokens=4096,
            temperature=0.2,
        ):
            yield StreamChunk(
                chunk_type="content",
                content=chunk.content,
                is_final=chunk.finish_reason is not None,
            )


# Register the agent
from app.agents.base import AgentRegistry
AgentRegistry.register(ResearcherAgent())
