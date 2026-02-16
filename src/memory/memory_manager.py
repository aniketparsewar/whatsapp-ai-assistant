"""
Memory Manager
==============

Unified interface for all memory layers.

This class orchestrates all memory types and provides a single interface
for the agent to interact with memory. It handles:
- Automatic context retrieval before responses
- Memory persistence and loading
- Cross-layer memory operations
"""

import asyncio
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.memory.short_term import ShortTermMemory
from src.memory.working_memory import WorkingMemory
from src.memory.long_term import LongTermMemory
from src.memory.profile_manager import ProfileManager
from src.utils.config import MemoryConfig
from src.utils.logger import get_logger


class MemoryManager:
    """
    Central memory orchestrator for the agent.
    
    This class manages all memory layers and provides unified access:
    - Short-term: Current conversation context
    - Working: Session notes and scratchpad
    - Long-term: Curated knowledge from MEMORY.md
    - Profile: USER.md, SOUL.md, TOOLS.md
    - Task State: Heartbeat and cron state
    
    Usage:
        memory = MemoryManager(config)
        await memory.initialize()
        
        # Store conversation
        await memory.add_message("user", "Hello!")
        
        # Recall before responding
        context = await memory.recall_context("user_query")
        
        # Persist important info
        await memory.remember_decision("Important decision made")
    """
    
    def __init__(self, config: MemoryConfig):
        """
        Initialize the memory manager.
        
        Args:
            config: Memory configuration
        """
        self.config = config
        self.logger = get_logger(__name__, component="memory")
        
        # Initialize all memory layers
        self.short_term = ShortTermMemory(ttl=config.short_term_ttl)
        self.working = WorkingMemory(
            memory_dir=config.memory_dir,
            auto_save=config.working_memory_auto_save,
        )
        self.long_term = LongTermMemory(memory_dir=config.memory_dir)
        self.profile = ProfileManager(memory_dir=config.memory_dir)
        
        self._initialized = False
    
    async def initialize(self) -> None:
        """
        Initialize all memory layers.
        
        This should be called before using the memory manager.
        """
        if self._initialized:
            return
        
        self.logger.info("Initializing memory manager...")
        
        # Initialize all layers concurrently
        await asyncio.gather(
            self.short_term.initialize(),
            self.working.initialize(),
            self.long_term.initialize(),
            self.profile.initialize(),
        )
        
        self._initialized = True
        self.logger.info("Memory manager initialized")
    
    async def shutdown(self) -> None:
        """Shutdown and persist all memory layers."""
        self.logger.info("Shutting down memory manager...")
        
        await asyncio.gather(
            self.working.save(),  # Persist working memory
            self.long_term.save(),
            self.profile.save(),
        )
        
        self._initialized = False
        self.logger.info("Memory manager shut down")
    
    # =========================================================================
    # Context Recall (Mandatory before answering)
    # =========================================================================
    
    async def recall_context(
        self,
        query: str,
        include_short_term: bool = True,
        include_working: bool = True,
        include_long_term: bool = True,
        include_profile: bool = True,
    ) -> Dict[str, Any]:
        """
        Recall relevant context from all memory layers.
        
        This is the MANDATORY recall step before answering about:
        - Prior work
        - Preferences
        - Todos
        - Decisions
        
        Args:
            query: The current query to find relevant context for
            include_short_term: Include conversation history
            include_working: Include session notes
            include_long_term: Include curated memory
            include_profile: Include user/agent profiles
            
        Returns:
            Dictionary with context from each layer
        """
        self.logger.debug("Recalling context", query=query[:50])
        
        context = {
            "timestamp": datetime.now().isoformat(),
            "query": query,
        }
        
        tasks = []
        
        if include_short_term:
            tasks.append(self._recall_short_term(context))
        if include_working:
            tasks.append(self._recall_working(context, query))
        if include_long_term:
            tasks.append(self._recall_long_term(context, query))
        if include_profile:
            tasks.append(self._recall_profile(context, query))
        
        await asyncio.gather(*tasks)
        
        return context
    
    async def _recall_short_term(self, context: Dict) -> None:
        """Recall short-term conversation history."""
        messages = self.short_term.get_recent_messages(limit=10)
        context["conversation_history"] = messages
    
    async def _recall_working(self, context: Dict, query: str) -> None:
        """Recall working memory notes."""
        notes = self.working.search_notes(query)
        context["working_notes"] = notes
    
    async def _recall_long_term(self, context: Dict, query: str) -> None:
        """Recall from long-term memory (MEMORY.md)."""
        relevant = self.long_term.search(query, limit=5)
        context["long_term_memory"] = relevant
        
        # Also include today's log
        today_log = self.long_term.get_today_log_preview()
        context["today_log_preview"] = today_log
    
    async def _recall_profile(self, context: Dict, query: str) -> None:
        """Recall relevant profile information."""
        # Determine which profile files are relevant
        relevant_profiles = self.profile.get_relevant_profiles(query)
        context["profiles"] = relevant_profiles
    
    # =========================================================================
    # Short-term Memory Operations
    # =========================================================================
    
    async def add_message(self, role: str, content: str, metadata: Optional[Dict] = None) -> None:
        """
        Add a message to short-term memory.
        
        Args:
            role: Message role (user/assistant/system/tool)
            content: Message content
            metadata: Optional metadata (timestamp, channel, etc.)
        """
        self.short_term.add_message(role, content, metadata)
    
    def get_conversation_history(self, limit: int = 20) -> List[Dict]:
        """Get recent conversation history."""
        return self.short_term.get_recent_messages(limit)
    
    def clear_conversation(self) -> None:
        """Clear short-term conversation history."""
        self.short_term.clear()
    
    # =========================================================================
    # Working Memory Operations
    # =========================================================================
    
    async def add_working_note(self, note: str, category: str = "general") -> None:
        """
        Add an ad-hoc note to working memory.
        
        These are session notes that may or may not be persisted.
        
        Args:
            note: The note content
            category: Note category for organization
        """
        self.working.add_note(note, category)
        if self.config.working_memory_auto_save:
            await self.working.save()
    
    async def get_working_notes(self, category: Optional[str] = None) -> List[str]:
        """Get working memory notes."""
        return self.working.get_notes(category)
    
    # =========================================================================
    # Long-term Memory Operations
    # =========================================================================
    
    async def remember_decision(self, decision: str, context: Optional[str] = None) -> None:
        """
        Remember a decision in long-term memory (MEMORY.md).
        
        This is for important decisions that should persist across sessions.
        
        Args:
            decision: The decision made
            context: Optional context about the decision
        """
        entry = f"## Decision ({datetime.now().isoformat()})\n\n{decision}\n"
        if context:
            entry += f"\n**Context:** {context}\n"
        
        await self.long_term.append_to_memory(entry)
        self.logger.info("Decision recorded in long-term memory")
    
    async def remember_preference(self, preference: str, category: str = "general") -> None:
        """
        Remember a user preference.
        
        Args:
            preference: The preference description
            category: Preference category (e.g., "communication", "scheduling")
        """
        await self.long_term.add_preference(preference, category)
    
    async def log_event(self, event: str, level: str = "info") -> None:
        """
        Log an event to today's daily log.
        
        Args:
            event: Event description
            level: Log level (info, warning, error)
        """
        await self.long_term.log_to_today(event, level)
    
    # =========================================================================
    # Profile Operations
    # =========================================================================
    
    async def update_user_profile(self, key: str, value: str) -> None:
        """
        Update the user profile (USER.md).
        
        Args:
            key: Profile key (e.g., "name", "preferred_tone")
            value: Profile value
        """
        await self.profile.update_user(key, value)
    
    async def get_user_profile(self) -> Dict[str, str]:
        """Get the complete user profile."""
        return await self.profile.get_user_profile()
    
    async def update_agent_persona(self, key: str, value: str) -> None:
        """
        Update the agent persona (SOUL.md).
        
        Args:
            key: Persona key (e.g., "tone", "response_style")
            value: Persona value
        """
        await self.profile.update_soul(key, value)
    
    async def update_tools_config(self, key: str, value: str) -> None:
        """
        Update tools configuration (TOOLS.md).
        
        Args:
            key: Config key
            value: Config value
        """
        await self.profile.update_tools(key, value)
    
    # =========================================================================
    # Task State Operations
    # =========================================================================
    
    async def update_heartbeat(self, check_type: str, timestamp: Optional[datetime] = None) -> None:
        """
        Update heartbeat state for a check type.
        
        Args:
            check_type: Type of check (e.g., "reminders", "indexing")
            timestamp: Timestamp (defaults to now)
        """
        await self.profile.update_heartbeat(check_type, timestamp)
    
    async def get_last_heartbeat(self, check_type: str) -> Optional[datetime]:
        """Get the last heartbeat timestamp for a check type."""
        return await self.profile.get_last_heartbeat(check_type)
