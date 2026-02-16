"""
Memory Module
=============

Multi-layered memory system for the agent.

This module implements a 6-layer memory architecture:
1. Short-term: Conversation context (session only)
2. Working: Ad-hoc notes (session + optional save)
3. Long-term: File-backed (MEMORY.md)
4. Profile: USER.md, SOUL.md, TOOLS.md
5. Task State: heartbeat-state.json
6. RAG Index: Vector database
"""

from src.memory.memory_manager import MemoryManager
from src.memory.short_term import ShortTermMemory
from src.memory.working_memory import WorkingMemory
from src.memory.long_term import LongTermMemory
from src.memory.profile_manager import ProfileManager

__all__ = [
    "MemoryManager",
    "ShortTermMemory",
    "WorkingMemory",
    "LongTermMemory",
    "ProfileManager",
]
