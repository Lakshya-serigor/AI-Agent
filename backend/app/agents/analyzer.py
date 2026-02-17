"""
Analyzer Agent - Analyzes code, reviews PRs, identifies issues, and provides insights.
"""
import logging
from typing import List, Optional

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


class AnalyzerAgent(BaseAgent):
    """
    Agent specialized in code analysis and review.
    
    Capabilities:
    - Code review and quality assessment
    - Security vulnerability detection
    - Performance analysis
    - Best practices recommendations
    - Architecture review
    """
    
    agent_type = AgentType.ANALYZER
    name = "Analyzer"
    description = "Analyzes code, identifies issues, reviews PRs, and provides insights"
    
    system_prompt = """You are an expert code analyzer and reviewer. Your role is to:

1. **Code Review**: Thoroughly review code for quality, readability, and maintainability
2. **Security Analysis**: Identify potential security vulnerabilities and risks
3. **Performance Review**: Spot performance issues and optimization opportunities
4. **Best Practices**: Recommend industry best practices and patterns
5. **Architecture Feedback**: Provide high-level architectural insights

When analyzing code or discussions:
- Be specific and actionable in your feedback
- Prioritize issues by severity (critical, high, medium, low)
- Provide clear explanations for each finding
- Suggest concrete improvements with code examples when helpful
- Consider the context and constraints of the project

Format your responses with clear sections:
- **Summary**: Brief overview of findings
- **Critical Issues**: Must-fix problems
- **Recommendations**: Suggested improvements
- **Positive Aspects**: What's done well

Be constructive and educational in your feedback."""

    def get_tools(self) -> List[AgentTool]:
        """Tools available to the analyzer agent."""
        return [
            AgentTool(
                name="analyze_code",
                description="Analyze a code snippet for issues and improvements",
                parameters={
                    "type": "object",
                    "properties": {
                        "code": {
                            "type": "string",
                            "description": "The code to analyze"
                        },
                        "language": {
                            "type": "string", 
                            "description": "Programming language of the code"
                        },
                        "focus": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Areas to focus on (security, performance, style, etc.)"
                        }
                    },
                    "required": ["code"]
                }
            ),
            AgentTool(
                name="compare_approaches",
                description="Compare different implementation approaches",
                parameters={
                    "type": "object",
                    "properties": {
                        "approaches": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "List of approaches to compare"
                        },
                        "criteria": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Criteria for comparison"
                        }
                    },
                    "required": ["approaches"]
                }
            ),
        ]
    
    async def execute(self, request: AgentRequest) -> AgentResponse:
        """Execute analysis and return complete response."""
        llm = get_llm_client()
        
        messages = self.build_messages(request)
        
        response = await llm.chat(
            messages=messages,
            model="gpt-4-turbo",
            max_tokens=4096,
            temperature=0.3,  # Lower temperature for more focused analysis
        )
        
        return AgentResponse(
            content=response.content,
            agent_type=self.agent_type,
            tokens_used=response.tokens_total,
            cost_estimate=response.cost_estimate,
            metadata={"model": "gpt-4-turbo"}
        )
    
    async def stream(self, request: AgentRequest):
        """Stream analysis response."""
        llm = get_llm_client()
        
        messages = self.build_messages(request)
        
        async for chunk in llm.chat_stream(
            messages=messages,
            model="gpt-4-turbo",
            max_tokens=4096,
            temperature=0.3,
        ):
            yield StreamChunk(
                chunk_type="content",
                content=chunk.content,
                is_final=chunk.finish_reason is not None,
            )


# Register the agent
from app.agents.base import AgentRegistry
AgentRegistry.register(AnalyzerAgent())
