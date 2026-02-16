"""
Context Retriever
=================

Retrieves relevant context from the vector store for LLM queries.

This module handles:
- Query preprocessing
- Multi-channel search
- Context formatting for LLM
"""

from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from src.rag.vector_store import VectorStore
from src.utils.config import RAGConfig
from src.utils.logger import get_logger


class ContextRetriever:
    """
    Retrieves relevant context for LLM queries.
    
    This class handles the retrieval part of RAG:
    1. Preprocess queries
    2. Search vector store
    3. Format results for LLM consumption
    
    Usage:
        retriever = ContextRetriever(config, vector_store)
        
        context = await retriever.retrieve(
            "What was discussed about the API?",
            channel_id="project-alpha",
        )
    """
    
    def __init__(self, config: RAGConfig, vector_store: VectorStore):
        """
        Initialize context retriever.
        
        Args:
            config: RAG configuration
            vector_store: Vector store instance
        """
        self.config = config
        self.vector_store = vector_store
        self.logger = get_logger(__name__, component="retriever")
    
    async def retrieve(
        self,
        query: str,
        channel_id: Optional[str] = None,
        since: Optional[datetime] = None,
        limit: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Retrieve relevant context for a query.
        
        Args:
            query: User query
            channel_id: Filter by channel (None for all channels)
            since: Only retrieve messages after this time
            limit: Maximum number of results
            
        Returns:
            Dictionary with retrieved context
        """
        if limit is None:
            limit = self.config.top_k_results
        
        self.logger.debug(
            "Retrieving context",
            query=query[:50],
            channel=channel_id,
        )
        
        # Preprocess query
        processed_query = self._preprocess_query(query)
        
        # Search vector store
        results = await self.vector_store.search(
            query=processed_query,
            channel_id=channel_id,
            limit=limit,
            since=since,
        )
        
        # Format for LLM
        formatted_context = self._format_for_llm(results)
        
        return {
            "query": query,
            "processed_query": processed_query,
            "results_count": len(results),
            "context_text": formatted_context,
            "sources": self._extract_sources(results),
        }
    
    async def retrieve_multi_channel(
        self,
        query: str,
        channel_ids: List[str],
        since: Optional[datetime] = None,
        limit_per_channel: int = 5,
    ) -> Dict[str, Any]:
        """
        Retrieve context from multiple channels.
        
        Args:
            query: User query
            channel_ids: List of channel IDs to search
            since: Time filter
            limit_per_channel: Max results per channel
            
        Returns:
            Combined context from all channels
        """
        self.logger.debug(
            "Multi-channel retrieval",
            query=query[:50],
            channels=len(channel_ids),
        )
        
        all_results = []
        channel_contexts = {}
        
        for channel_id in channel_ids:
            results = await self.vector_store.search(
                query=query,
                channel_id=channel_id,
                limit=limit_per_channel,
                since=since,
            )
            all_results.extend(results)
            channel_contexts[channel_id] = len(results)
        
        # Sort by similarity
        all_results.sort(key=lambda x: x["similarity"], reverse=True)
        
        # Take top results overall
        top_results = all_results[: self.config.top_k_results]
        
        return {
            "query": query,
            "total_results": len(all_results),
            "results_used": len(top_results),
            "channel_breakdown": channel_contexts,
            "context_text": self._format_for_llm(top_results),
            "sources": self._extract_sources(top_results),
        }
    
    async def retrieve_recent_context(
        self,
        channel_id: str,
        hours: int = 24,
        limit: int = 50,
    ) -> Dict[str, Any]:
        """
        Retrieve recent messages from a channel as context.
        
        Args:
            channel_id: Channel to retrieve from
            hours: How many hours back to look
            limit: Maximum messages
            
        Returns:
            Recent context
        """
        since = datetime.now() - timedelta(hours=hours)
        
        # Search with empty query to get recent messages
        # (This relies on vector similarity, so we use a generic query)
        results = await self.vector_store.search(
            query="recent messages",
            channel_id=channel_id,
            limit=limit,
            since=since,
        )
        
        # Sort by timestamp
        results.sort(
            key=lambda x: x["metadata"].get("timestamp", ""),
            reverse=True,
        )
        
        return {
            "channel_id": channel_id,
            "hours": hours,
            "messages_found": len(results),
            "context_text": self._format_for_llm(results, include_timestamps=True),
            "sources": self._extract_sources(results),
        }
    
    def _preprocess_query(self, query: str) -> str:
        """
        Preprocess query for better retrieval.
        
        - Remove question words
        - Extract key terms
        - Normalize
        """
        # Remove common question words
        question_words = ["what", "when", "where", "who", "why", "how", "is", "are", "was", "were"]
        words = query.lower().split()
        filtered = [w for w in words if w not in question_words]
        
        return " ".join(filtered) if filtered else query
    
    def _format_for_llm(
        self,
        results: List[Dict],
        include_timestamps: bool = False,
    ) -> str:
        """
        Format search results for LLM context.
        
        Args:
            results: Search results
            include_timestamps: Include timestamps in output
            
        Returns:
            Formatted context string
        """
        if not results:
            return "No relevant context found."
        
        formatted = []
        
        for i, result in enumerate(results, 1):
            content = result["content"]
            sender = result["metadata"].get("sender", "Unknown")
            
            entry = f"[{i}] {sender}: {content}"
            
            if include_timestamps:
                timestamp = result["metadata"].get("timestamp", "")
                if timestamp:
                    entry = f"[{i}] [{timestamp}] {sender}: {content}"
            
            formatted.append(entry)
        
        return "\n\n".join(formatted)
    
    def _extract_sources(self, results: List[Dict]) -> List[Dict]:
        """Extract source information for citations."""
        return [
            {
                "channel_id": r["metadata"].get("channel_id"),
                "message_id": r["metadata"].get("message_id"),
                "sender": r["metadata"].get("sender"),
                "timestamp": r["metadata"].get("timestamp"),
                "similarity": r["similarity"],
            }
            for r in results
        ]
