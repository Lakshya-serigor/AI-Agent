"""
Embedding Service for generating vector embeddings.
Uses OpenAI's text-embedding-3-small model by default.
"""
import asyncio
import hashlib
from typing import List, Optional
import httpx
import logging

from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class EmbeddingService:
    """
    Service for generating text embeddings using OpenAI API.
    
    Supports batching and caching for efficiency.
    """
    
    MODEL = "text-embedding-3-small"
    DIMENSIONS = 1536
    MAX_BATCH_SIZE = 100
    MAX_TOKENS_PER_REQUEST = 8000
    
    def __init__(self):
        self.api_key = settings.openai_api_key
        self.base_url = "https://api.openai.com/v1"
        self._cache = {}  # Simple in-memory cache
    
    def _get_cache_key(self, text: str) -> str:
        """Generate a cache key for text."""
        return hashlib.md5(text.encode()).hexdigest()
    
    async def get_embedding(self, text: str) -> Optional[List[float]]:
        """
        Get embedding for a single text.
        
        Args:
            text: The text to embed
            
        Returns:
            List of floats representing the embedding, or None if failed
        """
        if not text or not text.strip():
            return None
        
        # Check cache
        cache_key = self._get_cache_key(text)
        if cache_key in self._cache:
            return self._cache[cache_key]
        
        # If no API key, return mock embedding for development
        if not self.api_key or self.api_key == "your-openai-api-key":
            logger.warning("No OpenAI API key configured, returning mock embedding")
            return self._generate_mock_embedding(text)
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/embeddings",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": self.MODEL,
                        "input": text[:8000],  # Truncate to avoid token limit
                    },
                    timeout=30.0
                )
                
                if response.status_code == 200:
                    data = response.json()
                    embedding = data["data"][0]["embedding"]
                    
                    # Cache the result
                    self._cache[cache_key] = embedding
                    return embedding
                else:
                    logger.error(f"OpenAI API error: {response.status_code} - {response.text}")
                    return None
                    
        except Exception as e:
            logger.error(f"Failed to get embedding: {e}")
            return None
    
    async def get_embeddings_batch(
        self,
        texts: List[str]
    ) -> List[Optional[List[float]]]:
        """
        Get embeddings for multiple texts in batch.
        
        Args:
            texts: List of texts to embed
            
        Returns:
            List of embeddings (or None for failed ones)
        """
        if not texts:
            return []
        
        # Filter empty texts and track indices
        valid_texts = []
        valid_indices = []
        results = [None] * len(texts)
        
        for i, text in enumerate(texts):
            if text and text.strip():
                # Check cache first
                cache_key = self._get_cache_key(text)
                if cache_key in self._cache:
                    results[i] = self._cache[cache_key]
                else:
                    valid_texts.append(text[:8000])
                    valid_indices.append(i)
        
        if not valid_texts:
            return results
        
        # If no API key, return mock embeddings
        if not self.api_key or self.api_key == "your-openai-api-key":
            logger.warning("No OpenAI API key configured, returning mock embeddings")
            for i, text in zip(valid_indices, valid_texts):
                results[i] = self._generate_mock_embedding(text)
            return results
        
        # Process in batches
        for batch_start in range(0, len(valid_texts), self.MAX_BATCH_SIZE):
            batch_end = min(batch_start + self.MAX_BATCH_SIZE, len(valid_texts))
            batch_texts = valid_texts[batch_start:batch_end]
            batch_indices = valid_indices[batch_start:batch_end]
            
            try:
                async with httpx.AsyncClient() as client:
                    response = await client.post(
                        f"{self.base_url}/embeddings",
                        headers={
                            "Authorization": f"Bearer {self.api_key}",
                            "Content-Type": "application/json"
                        },
                        json={
                            "model": self.MODEL,
                            "input": batch_texts,
                        },
                        timeout=60.0
                    )
                    
                    if response.status_code == 200:
                        data = response.json()
                        for item in data["data"]:
                            idx = batch_indices[item["index"]]
                            embedding = item["embedding"]
                            results[idx] = embedding
                            
                            # Cache the result
                            cache_key = self._get_cache_key(texts[idx])
                            self._cache[cache_key] = embedding
                    else:
                        logger.error(f"OpenAI batch API error: {response.status_code}")
                        
            except Exception as e:
                logger.error(f"Failed to get batch embeddings: {e}")
        
        return results
    
    def _generate_mock_embedding(self, text: str) -> List[float]:
        """
        Generate a deterministic mock embedding for development/testing.
        Uses a simple hash-based approach to ensure same text = same embedding.
        """
        import hashlib
        
        # Create a deterministic seed from the text
        hash_bytes = hashlib.sha256(text.encode()).digest()
        
        # Generate embedding from hash bytes
        embedding = []
        for i in range(self.DIMENSIONS):
            # Use hash bytes cyclically
            byte_idx = i % len(hash_bytes)
            # Normalize to [-1, 1] range
            value = (hash_bytes[byte_idx] - 128) / 128.0
            embedding.append(value)
        
        # Normalize the vector
        magnitude = sum(v ** 2 for v in embedding) ** 0.5
        if magnitude > 0:
            embedding = [v / magnitude for v in embedding]
        
        return embedding
    
    def clear_cache(self):
        """Clear the embedding cache."""
        self._cache.clear()


# Global service instance
_embedding_service: Optional[EmbeddingService] = None


def get_embedding_service() -> EmbeddingService:
    """Get the global embedding service instance."""
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = EmbeddingService()
    return _embedding_service
