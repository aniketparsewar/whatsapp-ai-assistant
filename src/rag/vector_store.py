"""
Vector Store
============

ChromaDB wrapper for storing and querying message embeddings.

This provides semantic search capabilities over WhatsApp messages
using vector similarity.
"""

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import chromadb
from chromadb.config import Settings as ChromaSettings

from src.rag.embeddings import EmbeddingGenerator
from src.utils.config import RAGConfig
from src.utils.logger import get_logger


class VectorStore:
    """
    Vector database for message embeddings.
    
    Uses ChromaDB for efficient similarity search.
    Organizes data by channel for efficient filtering.
    
    Usage:
        store = VectorStore(config)
        await store.initialize()
        
        # Add messages
        await store.add_messages(channel_id, messages)
        
        # Search
        results = await store.search("project discussion", channel_id="xxx")
    """
    
    COLLECTION_NAME = "whatsapp_messages"
    
    def __init__(self, config: RAGConfig):
        """
        Initialize vector store.
        
        Args:
            config: RAG configuration
        """
        self.config = config
        self.logger = get_logger(__name__, component="vector_store")
        
        self._client: Optional[chromadb.AsyncClientAPI] = None
        self._collection: Optional[chromadb.Collection] = None
        self._embeddings = EmbeddingGenerator(config)
        
        self._initialized = False
    
    async def initialize(self) -> None:
        """Initialize ChromaDB client and collection."""
        if self._initialized:
            return
        
        self.logger.debug("Initializing vector store")
        
        # Ensure directory exists
        persist_dir = Path(self.config.chroma_persist_dir)
        persist_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize ChromaDB client
        self._client = chromadb.AsyncClient(
            ChromaSettings(
                chroma_db_impl="duckdb+parquet",
                persist_directory=str(persist_dir),
                anonymized_telemetry=False,
            )
        )
        
        # Get or create collection
        self._collection = await self._client.get_or_create_collection(
            name=self.COLLECTION_NAME,
            metadata={"description": "WhatsApp message embeddings"},
        )
        
        # Initialize embedding generator
        await self._embeddings.initialize()
        
        self._initialized = True
        self.logger.info("Vector store initialized")
    
    async def add_messages(
        self,
        channel_id: str,
        messages: List[Dict[str, Any]],
    ) -> None:
        """
        Add messages to the vector store.
        
        Args:
            channel_id: Channel identifier
            messages: List of message dictionaries with:
                - id: Message ID
                - content: Message text
                - sender: Sender name/ID
                - timestamp: Message timestamp
        """
        if not messages:
            return
        
        self.logger.debug(
            "Adding messages to vector store",
            channel=channel_id,
            count=len(messages),
        )
        
        # Prepare data
        ids = []
        documents = []
        metadatas = []
        
        for msg in messages:
            # Unique ID: channel_id + message_id
            msg_id = f"{channel_id}_{msg['id']}"
            ids.append(msg_id)
            documents.append(msg["content"])
            metadatas.append({
                "channel_id": channel_id,
                "message_id": msg["id"],
                "sender": msg.get("sender", "unknown"),
                "timestamp": msg.get("timestamp", ""),
            })
        
        # Generate embeddings
        embeddings = await self._embeddings.embed(documents)
        
        # Add to collection
        await self._collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
        )
        
        self.logger.debug("Messages added to vector store", count=len(messages))
    
    async def search(
        self,
        query: str,
        channel_id: Optional[str] = None,
        limit: int = 10,
        since: Optional[datetime] = None,
    ) -> List[Dict[str, Any]]:
        """
        Search for similar messages.
        
        Args:
            query: Search query
            channel_id: Filter by channel (None for all)
            limit: Maximum results
            since: Filter messages after this time
            
        Returns:
            List of matching messages with similarity scores
        """
        self.logger.debug(
            "Searching vector store",
            query=query[:50],
            channel=channel_id,
            limit=limit,
        )
        
        # Build where clause for filtering
        where = {}
        if channel_id:
            where["channel_id"] = channel_id
        
        # Generate query embedding
        query_embedding = await self._embeddings.embed_single(query)
        
        # Search
        results = await self._collection.query(
            query_embeddings=[query_embedding],
            n_results=limit,
            where=where if where else None,
        )
        
        # Format results
        formatted = []
        if results["ids"] and results["ids"][0]:
            for i, doc_id in enumerate(results["ids"][0]):
                formatted.append({
                    "id": doc_id,
                    "content": results["documents"][0][i],
                    "metadata": results["metadatas"][0][i],
                    "distance": results["distances"][0][i],
                    "similarity": 1 - results["distances"][0][i],
                })
        
        # Filter by time if specified
        if since:
            formatted = [
                r for r in formatted
                if r["metadata"].get("timestamp")
                and datetime.fromisoformat(r["metadata"]["timestamp"]) > since
            ]
        
        # Filter by similarity threshold
        formatted = [
            r for r in formatted
            if r["similarity"] >= self.config.similarity_threshold
        ]
        
        self.logger.debug("Search completed", results=len(formatted))
        return formatted
    
    async def delete_channel(self, channel_id: str) -> None:
        """
        Delete all messages from a channel.
        
        Args:
            channel_id: Channel to delete
        """
        await self._collection.delete(
            where={"channel_id": channel_id}
        )
        self.logger.info("Channel deleted from vector store", channel=channel_id)
    
    async def get_stats(self) -> Dict[str, Any]:
        """
        Get vector store statistics.
        
        Returns:
            Dictionary with statistics
        """
        count = await self._collection.count()
        
        return {
            "total_messages": count,
            "collection_name": self.COLLECTION_NAME,
            "persist_directory": self.config.chroma_persist_dir,
            "embedding_model": self.config.embedding_model,
            "embedding_cache": self._embeddings.get_cache_stats(),
        }
    
    async def clear(self) -> None:
        """Clear all data from the vector store."""
        await self._client.delete_collection(self.COLLECTION_NAME)
        self._collection = await self._client.create_collection(
            name=self.COLLECTION_NAME,
            metadata={"description": "WhatsApp message embeddings"},
        )
        self.logger.warning("Vector store cleared")
