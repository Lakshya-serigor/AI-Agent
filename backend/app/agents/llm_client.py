"""
LLM Client - Unified interface for LLM providers (OpenAI, Anthropic).
"""
import json
from typing import List, Dict, Any, Optional, AsyncIterator
from dataclasses import dataclass
import httpx
import logging

from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


@dataclass
class LLMResponse:
    """Response from LLM call."""
    content: str
    role: str = "assistant"
    finish_reason: str = "stop"
    tokens_prompt: int = 0
    tokens_completion: int = 0
    tokens_total: int = 0
    tool_calls: List[Dict[str, Any]] = None
    
    @property
    def cost_estimate(self) -> float:
        """Estimate cost based on token usage (GPT-4 Turbo pricing)."""
        # GPT-4 Turbo: $0.01/1K input, $0.03/1K output
        input_cost = (self.tokens_prompt / 1000) * 0.01
        output_cost = (self.tokens_completion / 1000) * 0.03
        return round(input_cost + output_cost, 6)


@dataclass 
class StreamChunk:
    """A chunk from streaming response."""
    content: str
    finish_reason: Optional[str] = None
    tool_calls: List[Dict[str, Any]] = None


class LLMClient:
    """
    Unified LLM client supporting OpenAI and Anthropic.
    """
    
    def __init__(self, provider: str = "openai"):
        self.provider = provider
        self.api_key = settings.openai_api_key
        
        if provider == "openai":
            self.base_url = "https://api.openai.com/v1"
        elif provider == "anthropic":
            self.base_url = "https://api.anthropic.com/v1"
        else:
            raise ValueError(f"Unsupported provider: {provider}")
    
    async def chat(
        self,
        messages: List[Dict[str, str]],
        model: str = "gpt-4-turbo",
        max_tokens: int = 4096,
        temperature: float = 0.7,
        tools: List[Dict[str, Any]] = None,
        stream: bool = False,
    ) -> LLMResponse:
        """
        Send a chat completion request.
        
        Args:
            messages: List of message dicts with role and content
            model: Model to use
            max_tokens: Maximum tokens in response
            temperature: Sampling temperature
            tools: Optional list of tool definitions
            stream: Whether to stream the response
            
        Returns:
            LLMResponse with the completion
        """
        if not self.api_key or self.api_key == "your-openai-api-key":
            logger.warning("No OpenAI API key, returning mock response")
            return self._mock_response(messages)
        
        if stream:
            # For streaming, collect chunks and return final response
            chunks = []
            async for chunk in self.chat_stream(messages, model, max_tokens, temperature, tools):
                chunks.append(chunk.content)
            return LLMResponse(
                content="".join(chunks),
                finish_reason="stop"
            )
        
        payload = {
            "model": model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json"
                    },
                    json=payload,
                    timeout=120.0
                )
                
                if response.status_code == 200:
                    data = response.json()
                    choice = data["choices"][0]
                    usage = data.get("usage", {})
                    
                    return LLMResponse(
                        content=choice["message"].get("content", ""),
                        role=choice["message"]["role"],
                        finish_reason=choice.get("finish_reason", "stop"),
                        tokens_prompt=usage.get("prompt_tokens", 0),
                        tokens_completion=usage.get("completion_tokens", 0),
                        tokens_total=usage.get("total_tokens", 0),
                        tool_calls=choice["message"].get("tool_calls"),
                    )
                else:
                    logger.error(f"LLM API error: {response.status_code} - {response.text}")
                    return LLMResponse(
                        content=f"Error: API returned {response.status_code}",
                        finish_reason="error"
                    )
                    
        except Exception as e:
            logger.error(f"LLM request failed: {e}")
            return LLMResponse(
                content=f"Error: {str(e)}",
                finish_reason="error"
            )
    
    async def chat_stream(
        self,
        messages: List[Dict[str, str]],
        model: str = "gpt-4-turbo",
        max_tokens: int = 4096,
        temperature: float = 0.7,
        tools: List[Dict[str, Any]] = None,
    ) -> AsyncIterator[StreamChunk]:
        """
        Stream a chat completion response.
        
        Yields:
            StreamChunk objects as they arrive
        """
        if not self.api_key or self.api_key == "your-openai-api-key":
            logger.warning("No OpenAI API key, returning mock stream")
            mock = self._mock_response(messages)
            # Simulate streaming by yielding word by word
            words = mock.content.split()
            for i, word in enumerate(words):
                yield StreamChunk(content=word + " ")
            yield StreamChunk(content="", finish_reason="stop")
            return
        
        payload = {
            "model": model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": True,
        }
        
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"
        
        try:
            async with httpx.AsyncClient() as client:
                async with client.stream(
                    "POST",
                    f"{self.base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json"
                    },
                    json=payload,
                    timeout=120.0
                ) as response:
                    async for line in response.aiter_lines():
                        if line.startswith("data: "):
                            data_str = line[6:]
                            if data_str == "[DONE]":
                                yield StreamChunk(content="", finish_reason="stop")
                                return
                            
                            try:
                                data = json.loads(data_str)
                                choice = data["choices"][0]
                                delta = choice.get("delta", {})
                                
                                yield StreamChunk(
                                    content=delta.get("content", ""),
                                    finish_reason=choice.get("finish_reason"),
                                    tool_calls=delta.get("tool_calls"),
                                )
                            except json.JSONDecodeError:
                                continue
                                
        except Exception as e:
            logger.error(f"LLM stream failed: {e}")
            yield StreamChunk(content=f"Error: {str(e)}", finish_reason="error")
    
    def _mock_response(self, messages: List[Dict[str, str]]) -> LLMResponse:
        """Generate a mock response for development without API key."""
        user_message = messages[-1].get("content", "") if messages else ""
        
        # Generate a contextual mock response
        mock_content = f"""I've analyzed your request: "{user_message[:100]}..."

**Analysis Summary:**

Based on the context provided, here are my findings:

1. **Key Points Identified:**
   - The request involves analyzing the given context
   - Multiple aspects need consideration
   - A structured approach would be beneficial

2. **Recommendations:**
   - Consider breaking down the problem into smaller parts
   - Review existing implementations for patterns
   - Document decisions for future reference

3. **Next Steps:**
   - Gather additional requirements if needed
   - Create a detailed implementation plan
   - Set up proper testing procedures

*Note: This is a mock response generated without an active LLM API connection. Configure your OPENAI_API_KEY for real AI responses.*
"""
        
        return LLMResponse(
            content=mock_content,
            role="assistant",
            finish_reason="stop",
            tokens_prompt=len(str(messages)) // 4,
            tokens_completion=len(mock_content) // 4,
            tokens_total=(len(str(messages)) + len(mock_content)) // 4,
        )


# Global client instance
_llm_client: Optional[LLMClient] = None


def get_llm_client(provider: str = "openai") -> LLMClient:
    """Get the LLM client instance."""
    global _llm_client
    if _llm_client is None or _llm_client.provider != provider:
        _llm_client = LLMClient(provider)
    return _llm_client
