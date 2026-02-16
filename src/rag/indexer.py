"""
Message Indexer
===============

Periodically indexes WhatsApp messages into the vector store.

This runs on a schedule to keep the RAG index up-to-date.
"""

import asyncio
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from src.rag.vector_store import VectorStore
from src.utils.config import RAGConfig
from src.utils.logger import get_logger


class MessageIndexer:
    """
    Indexes WhatsApp messages into the vector store.
    
    Runs periodically to fetch new messages and add them to the index.
    Maintains a sliding window of messages per channel.
    
    Usage:
        indexer = MessageIndexer(config, vector_store, whatsapp_client)
        await indexer.initialize()
        
        # Start periodic indexing
        await indexer.start()
        
        # Or index manually
        await indexer.index_channel("channel_id")
    """
    
    def __init__(
        self,
        config: RAGConfig,
        vector_store: VectorStore,
        whatsapp_client: Any,  # WhatsApp client for fetching messages
    ):
        """
        Initialize message indexer.
        
        Args:
            config: RAG configuration
            vector_store: Vector store instance
            whatsapp_client: WhatsApp client for fetching messages
        """
        self.config = config
        self.vector_store = vector_store
        self.whatsapp = whatsapp_client
        self.logger = get_logger(__name__, component="indexer")
        
        self._running = False
        self._task: Optional[asyncio.Task] = None
        self._last_indexed: Dict[str, datetime] = {}  # channel -> timestamp
    
    async def initialize(self) -> None:
        """Initialize the indexer."""
        self.logger.debug("Initializing message indexer")
    
    async def start(self) -> None:
        """Start periodic indexing."""
        if self._running:
            return
        
        self._running = True
        self._task = asyncio.create_task(self._indexing_loop())
        self.logger.info("Message indexer started")
    
    async def stop(self) -> None:
        """Stop periodic indexing."""
        if not self._running:
            return
        
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        
        self.logger.info("Message indexer stopped")
    
    async def _indexing_loop(self) -> None:
        """Main indexing loop."""
        interval = self.config.index_interval_minutes * 60  # Convert to seconds
        
        while self._running:
            try:
                await self.index_all_channels()
            except Exception as e:
                self.logger.error("Indexing error", error=str(e))
            
            # Wait for next interval
            await asyncio.sleep(interval)
    
    async def index_all_channels(self) -> None:
        """Index all available channels."""
        self.logger.debug("Starting indexing run")
        
        # Get list of channels
        channels = await self.whatsapp.get_channels()
        
        for channel in channels:
            try:
                await self.index_channel(channel["id"])
            except Exception as e:
                self.logger.error(
                    "Failed to index channel",
                    channel=channel.get("name", "unknown"),
                    error=str(e),
                )
        
        self.logger.debug("Indexing run completed", channels=len(channels))
    
    async def index_channel(self, channel_id: str) -> int:
        """
        Index messages from a specific channel.
        
        Args:
            channel_id: Channel to index
            
        Returns:
            Number of messages indexed
        """
        # Get last indexed timestamp for this channel
        since = self._last_indexed.get(channel_id)
        
        # Fetch messages
        messages = await self.whatsapp.get_messages(
            channel_id=channel_id,
            limit=self.config.max_messages_per_channel,
            since=since,
        )
        
        if not messages:
            return 0
        
        # Filter out already indexed messages
        new_messages = [
            msg for msg in messages
            if not since or msg.get("timestamp", datetime.min) > since
        ]
        
        if not new_messages:
            return 0
        
        # Add to vector store
        await self.vector_store.add_messages(channel_id, new_messages)
        
        # Update last indexed timestamp
        timestamps = [
            msg.get("timestamp", datetime.min)
            for msg in new_messages
            if msg.get("timestamp")
        ]
        if timestamps:
            self._last_indexed[channel_id] = max(timestamps)
        
        self.logger.debug(
            "Channel indexed",
            channel=channel_id,
            new_messages=len(new_messages),
        )
        
        return len(new_messages)
    
    async def index_channels_batch(self, channel_ids: List[str]) -> Dict[str, int]:
        """
        Index multiple channels concurrently.
        
        Args:
            channel_ids: List of channel IDs
            
        Returns:
            Dictionary mapping channel_id to indexed count
        """
        tasks = [self.index_channel(cid) for cid in channel_ids]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        return {
            cid: (result if not isinstance(result, Exception) else 0)
            for cid, result in zip(channel_ids, results)
        }
    
    def get_indexing_status(self) -> Dict[str, Any]:
        """
        Get current indexing status.
        
        Returns:
            Dictionary with indexing status
        """
        return {
            "running": self._running,
            "last_indexed": {
                k: v.isoformat() for k, v in self._last_indexed.items()
            },
            "channels_tracked": len(self._last_indexed),
            "interval_minutes": self.config.index_interval_minutes,
        }
