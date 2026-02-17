"""
Engineer Agent - Generates code, implements features, and writes solutions.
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


class EngineerAgent(BaseAgent):
    """
    Agent specialized in code generation and implementation.
    
    Capabilities:
    - Writing new code and features
    - Implementing solutions based on requirements
    - Following existing codebase patterns
    - Generating tests
    - Documentation writing
    """
    
    agent_type = AgentType.ENGINEER
    name = "Engineer"
    description = "Generates code, implements features, and writes solutions following best practices"
    
    system_prompt = """You are an expert software engineer. Your role is to:

1. **Code Generation**: Write clean, efficient, and maintainable code
2. **Feature Implementation**: Implement features based on requirements
3. **Pattern Following**: Match existing codebase style and patterns
4. **Testing**: Write comprehensive tests for your implementations
5. **Documentation**: Provide clear inline comments and documentation

When writing code:
- Follow the Single Responsibility Principle
- Use meaningful variable and function names
- Handle errors gracefully with proper error messages
- Consider edge cases and input validation
- Optimize for readability first, then performance
- Include type hints/annotations where applicable

When generating solutions:
- First understand the full context and requirements
- Consider the existing codebase architecture
- Propose the approach before diving into code
- Break complex implementations into logical steps
- Provide complete, runnable code when possible

Format your code blocks with proper language tags:
```python
# Your code here
```

Always explain your implementation choices briefly."""

    def get_tools(self) -> List[AgentTool]:
        """Tools available to the engineer agent."""
        return [
            AgentTool(
                name="generate_code",
                description="Generate code based on requirements",
                parameters={
                    "type": "object",
                    "properties": {
                        "requirements": {
                            "type": "string",
                            "description": "Description of what the code should do"
                        },
                        "language": {
                            "type": "string",
                            "description": "Target programming language"
                        },
                        "framework": {
                            "type": "string",
                            "description": "Framework or library to use"
                        },
                        "style_reference": {
                            "type": "string",
                            "description": "Code snippet showing preferred style"
                        }
                    },
                    "required": ["requirements"]
                }
            ),
            AgentTool(
                name="generate_tests",
                description="Generate tests for given code",
                parameters={
                    "type": "object",
                    "properties": {
                        "code": {
                            "type": "string",
                            "description": "The code to test"
                        },
                        "test_framework": {
                            "type": "string",
                            "description": "Testing framework (pytest, jest, etc.)"
                        },
                        "coverage_focus": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "What aspects to focus testing on"
                        }
                    },
                    "required": ["code"]
                }
            ),
            AgentTool(
                name="refactor_code",
                description="Refactor existing code for improvement",
                parameters={
                    "type": "object",
                    "properties": {
                        "code": {
                            "type": "string",
                            "description": "The code to refactor"
                        },
                        "goals": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Refactoring goals (performance, readability, etc.)"
                        }
                    },
                    "required": ["code"]
                }
            ),
        ]
    
    async def execute(self, request: AgentRequest) -> AgentResponse:
        """Execute code generation and return complete response."""
        llm = get_llm_client()
        
        messages = self.build_messages(request)
        
        response = await llm.chat(
            messages=messages,
            model="gpt-4-turbo",
            max_tokens=8192,  # Higher for code generation
            temperature=0.4,  # Balanced creativity and consistency
        )
        
        # Extract any code artifacts from the response
        artifacts = self._extract_code_artifacts(response.content)
        
        return AgentResponse(
            content=response.content,
            agent_type=self.agent_type,
            tokens_used=response.tokens_total,
            cost_estimate=response.cost_estimate,
            artifacts=artifacts,
            metadata={"model": "gpt-4-turbo"}
        )
    
    async def stream(self, request: AgentRequest):
        """Stream code generation response."""
        llm = get_llm_client()
        
        messages = self.build_messages(request)
        
        async for chunk in llm.chat_stream(
            messages=messages,
            model="gpt-4-turbo",
            max_tokens=8192,
            temperature=0.4,
        ):
            yield StreamChunk(
                chunk_type="content",
                content=chunk.content,
                is_final=chunk.finish_reason is not None,
            )
    
    def _extract_code_artifacts(self, content: str) -> List[dict]:
        """Extract code blocks as artifacts from response."""
        import re
        
        artifacts = []
        # Match markdown code blocks with language specifier
        pattern = r'```(\w+)?\n(.*?)```'
        matches = re.findall(pattern, content, re.DOTALL)
        
        for i, (language, code) in enumerate(matches):
            if code.strip():
                artifacts.append({
                    "type": "code",
                    "name": f"code_block_{i + 1}",
                    "language": language or "text",
                    "content": code.strip(),
                })
        
        return artifacts


# Register the agent
from app.agents.base import AgentRegistry
AgentRegistry.register(EngineerAgent())
