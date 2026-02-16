"""
Tests for Memory System
=======================
"""

import pytest
from src.memory.short_term import ShortTermMemory
from src.memory.working_memory import WorkingMemory
from src.utils.config import MemoryConfig


class TestShortTermMemory:
    """Tests for short-term memory."""
    
    async def test_add_message(self):
        memory = ShortTermMemory()
        await memory.initialize()
        
        memory.add_message("user", "Hello!")
        assert len(memory) == 1
    
    async def test_get_recent_messages(self):
        memory = ShortTermMemory()
        await memory.initialize()
        
        memory.add_message("user", "Message 1")
        memory.add_message("assistant", "Message 2")
        
        messages = memory.get_recent_messages(limit=2)
        assert len(messages) == 2
        assert messages[0]["role"] == "user"
    
    async def test_search_messages(self):
        memory = ShortTermMemory()
        await memory.initialize()
        
        memory.add_message("user", "Hello world")
        memory.add_message("user", "Goodbye world")
        
        results = memory.search_messages("hello")
        assert len(results) == 1
        assert "Hello" in results[0]["content"]


class TestWorkingMemory:
    """Tests for working memory."""
    
    async def test_add_note(self, tmp_path):
        memory = WorkingMemory(memory_dir=str(tmp_path))
        await memory.initialize()
        
        note_id = memory.add_note("Test note", category="test")
        assert note_id is not None
        
        notes = memory.get_notes()
        assert len(notes) == 1
    
    async def test_search_notes(self, tmp_path):
        memory = WorkingMemory(memory_dir=str(tmp_path))
        await memory.initialize()
        
        memory.add_note("Important meeting at 3pm", category="reminders")
        memory.add_note("Buy groceries", category="tasks")
        
        results = memory.search_notes("meeting")
        assert len(results) == 1
        assert "meeting" in results[0]["content"].lower()
