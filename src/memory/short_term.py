"""
Short-term Memory
=================

In-memory conversation context for the current session.

This layer stores the recent conversation history in memory only.
It is NOT persisted and is cleared when the session ends.

Characteristics:
- Fast access (in-memory dict)
- Time-based expiration (TTL)
- Limited capacity (circular buffer)
- No persistence
"""

import time
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from src.utils.logger import get_logger


@dataclass
class Message:
    """A single message in the conversation."""
    role: str  # user, assistant, system, tool
    content: str
    timestamp: float = field(default_factory=time.time)
    metadata: Dict[str, Any] = field(default_factory=dict)


class ShortTermMemory:
    """
    Short-term conversation memory.
    
    This stores the recent conversation history in memory.
    It's designed for fast access and automatic cleanup.
    
    Usage:
        memory = ShortTermMemory(ttl=3600)
        await memory.initialize()
        
        memory.add_message("user", "Hello!")
        memory.add_message("assistant", "Hi there!")
        
        recent = memory.get_recent_messages(5)
    """
    
    def __init__(self, ttl: int = 3600, max_messages: int = 100):
        """
        Initialize short-term memory.
        
        Args:
            ttl: Time-to-live in seconds (for expiration, if implemented)
            max_messages: Maximum number of messages to store
        """
        self.ttl = ttl
        self.max_messages = max_messages
        self.logger = get_logger(__name__, component="short_term_memory")
        
        # Use deque for efficient append/pop from both ends
        self._messages: deque = deque(maxlen=max_messages)
        self._initialized = False
    
    async def initialize(self) -> None:
        """Initialize the short-term memory."""
        if self._initialized:
            return
        
        self.logger.debug("Initializing short-term memory")
        self._initialized = True
    
    def add_message(
        self,
        role: str,
        content: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Add a message to short-term memory.
        
        Args:
            role: Message role (user/assistant/system/tool)
            content: Message content
            metadata: Optional metadata (channel, timestamp, etc.)
        """
        message = Message(
            role=role,
            content=content,
            timestamp=time.time(),
            metadata=metadata or {},
        )
        self._messages.append(message)
        
        self.logger.debug(
            "Message added",
            role=role,
            content_preview=content[:50] if content else "",
        )
    
    def get_recent_messages(self, limit: int = 20) -> List[Dict[str, Any]]:
        """
        Get recent messages from memory.
        
        Args:
            limit: Maximum number of messages to return
            
        Returns:
            List of message dictionaries
        """
        messages = list(self._messages)[-limit:]
        return [
            {
                "role": msg.role,
                "content": msg.content,
                "timestamp": msg.timestamp,
                "metadata": msg.metadata,
            }
            for msg in messages
        ]
    
    def get_messages_by_role(self, role: str) -> List[Dict[str, Any]]:
        """
        Get all messages with a specific role.
        
        Args:
            role: Role to filter by
            
        Returns:
            List of matching messages
        """
        return [
            {
                "role": msg.role,
                "content": msg.content,
                "timestamp": msg.timestamp,
                "metadata": msg.metadata,
            }
            for msg in self._messages
            if msg.role == role
        ]
    
    def search_messages(self, keyword: str) -> List[Dict[str, Any]]:
        """
        Search for messages containing a keyword.
        
        Args:
            keyword: Keyword to search for
            
        Returns:
            List of matching messages
        """
        keyword_lower = keyword.lower()
        return [
            {
                "role": msg.role,
                "content": msg.content,
                "timestamp": msg.timestamp,
                "metadata": msg.metadata,
            }
            for msg in self._messages
            if keyword_lower in msg.content.lower()
        ]
    
    def clear(self) -> None:
        """Clear all messages from short-term memory."""
        self._messages.clear()
        self.logger.debug("Short-term memory cleared")
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get memory statistics.
        
        Returns:
            Dictionary with memory stats
        """
        roles = {}
        for msg in self._messages:
            roles[msg.role] = roles.get(msg.role, 0) + 1
        
        return {
            "total_messages": len(self._messages),
            "max_messages": self.max_messages,
            "role_distribution": roles,
            "oldest_message_age": (
                time.time() - self._messages[0].timestamp
                if self._messages else 0
            ),
        }
    
    def is_empty(self) -> bool:
        """Check if memory is empty."""
        return len(self._messages) == 0
    
    def __len__(self) -> int:
        """Return the number of messages in memory."""
        return len(self._messages)
