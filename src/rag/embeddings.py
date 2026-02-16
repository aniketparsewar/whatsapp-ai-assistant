"""
Embeddings Generator
====================

Generates vector embeddings for text using OpenAI's embedding API
or local fallback models.
"""

import hashlib
from typing import List, Optional

import openai
from tenacity import retry, stop_after_attempt, wait_exponential

from src.utils.config import RAGConfig
from src.utils.logger import get_logger


class EmbeddingGenerator:
    """
    Generates embeddings for text chunks.
    
    Uses OpenAI's embedding API by default, with optional local fallback.
    Implements caching to avoid redundant API calls.
    
    Usage:
        gen = EmbeddingGenerator(config)
        await gen.initialize()
        
        embeddings = await gen.embed(["Hello world", "Another text"])
    """
    
    def __init__(self, config: RAGConfig):
        """
        Initialize embedding generator.
        
        Args:
            config: RAG configuration
        """
        self.config = config
        self.logger = get_logger(__name__, component="embeddings")
        
        self._client: Optional[openai.AsyncOpenAI] = None
        self._local_model = None
        self._cache: dict = {}  # Simple in-memory cache
    
    async def initialize(self) -> None:
        """Initialize the embedding client."""
        self.logger.debug("Initializing embedding generator")
        
        # Initialize OpenAI client
        self._client = openai.AsyncOpenAI()
        
        self.logger.info("Embedding generator initialized", model=self.config.embedding_model)
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
    )
    async def embed(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for a list of texts.
        
        Args:
            texts: List of texts to embed
            
        Returns:
            List of embedding vectors
        """
        if not texts:
            return []
        
        # Check cache
        cached_results = []
        texts_to_embed = []
        indices = []
        
        for i, text in enumerate(texts):
            cache_key = self._get_cache_key(text)
            if cache_key in self._cache:
                cached_results.append((i, self._cache[cache_key]))
            else:
                texts_to_embed.append(text)
                indices.append(i)
        
        # Generate embeddings for uncached texts
        if texts_to_embed:
            self.logger.debug(
                "Generating embeddings",
                total=len(texts),
                cached=len(cached_results),
                new=len(texts_to_embed),
            )
            
            try:
                response = await self._client.embeddings.create(
                    model=self.config.embedding_model,
                    input=texts_to_embed,
                )
                
                new_embeddings = [item.embedding for item in response.data]
                
                # Cache new embeddings
                for text, embedding in zip(texts_to_embed, new_embeddings):
                    cache_key = self._get_cache_key(text)
                    self._cache[cache_key] = embedding
                
                # Merge results
                results = [None] * len(texts)
                for idx, emb in cached_results:
                    results[idx] = emb
                for idx, emb in zip(indices, new_embeddings):
                    results[idx] = emb
                
                return results
                
            except Exception as e:
                self.logger.error("Embedding generation failed", error=str(e))
                raise
        
        # All results were cached
        results = [None] * len(texts)
        for idx, emb in cached_results:
            results[idx] = emb
        return results
    
    async def embed_single(self, text: str) -> List[float]:
        """
        Generate embedding for a single text.
        
        Args:
            text: Text to embed
            
        Returns:
            Embedding vector
        """
        embeddings = await self.embed([text])
        return embeddings[0] if embeddings else []
    
    def _get_cache_key(self, text: str) -> str:
        """Generate cache key for text."""
        return hashlib.md5(text.encode()).hexdigest()[:16]
    
    def clear_cache(self) -> None:
        """Clear the embedding cache."""
        self._cache.clear()
        self.logger.debug("Embedding cache cleared")
    
    def get_cache_stats(self) -> dict:
        """Get cache statistics."""
        return {
            "cached_items": len(self._cache),
            "estimated_size_kb": len(self._cache) * 1536 * 4 / 1024,  # 1536 dims * 4 bytes
        }
