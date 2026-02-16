"""
Working Memory
==============

Ad-hoc notes and scratchpad for the current session.

Working memory is for temporary notes, scratch calculations,
and session-specific information that might be useful but
may not need to be persisted.

Characteristics:
- Session-scoped (cleared on restart unless saved)
- Fast access (in-memory)
- Optional persistence to file
- Organized by categories
"""

import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.utils.logger import get_logger


@dataclass
class Note:
    """A single working memory note."""
    content: str
    category: str
    timestamp: float = field(default_factory=time.time)
    id: str = field(default_factory=lambda: str(time.time()))


class WorkingMemory:
    """
    Working memory for session notes and scratchpad.
    
    This is like a scratchpad where the agent can jot down
temporary notes, calculations, and thoughts during a session.
    
    Usage:
        memory = WorkingMemory("./memory")
        await memory.initialize()
        
        memory.add_note("User prefers formal tone", category="preferences")
        memory.add_note("Meeting at 3pm", category="reminders")
        
        notes = memory.search_notes("meeting")
    """
    
    def __init__(
        self,
        memory_dir: str = "./memory",
        auto_save: bool = True,
        save_interval: int = 300,
    ):
        """
        Initialize working memory.
        
        Args:
            memory_dir: Directory for memory files
            auto_save: Automatically save to file
            save_interval: Minimum seconds between saves
        """
        self.memory_dir = Path(memory_dir)
        self.auto_save = auto_save
        self.save_interval = save_interval
        self.logger = get_logger(__name__, component="working_memory")
        
        self._notes: List[Note] = []
        self._last_save = 0.0
        self._initialized = False
        
        # File path for persistence
        self._file_path = self.memory_dir / "working_memory.json"
    
    async def initialize(self) -> None:
        """Initialize and load existing working memory."""
        if self._initialized:
            return
        
        self.logger.debug("Initializing working memory")
        
        # Ensure directory exists
        self.memory_dir.mkdir(parents=True, exist_ok=True)
        
        # Load existing notes if file exists
        if self._file_path.exists():
            await self.load()
        
        self._initialized = True
    
    def add_note(self, content: str, category: str = "general") -> str:
        """
        Add a note to working memory.
        
        Args:
            content: Note content
            category: Note category for organization
            
        Returns:
            Note ID
        """
        note = Note(content=content, category=category)
        self._notes.append(note)
        
        self.logger.debug(
            "Note added",
            category=category,
            preview=content[:50],
        )
        
        return note.id
    
    def get_notes(
        self,
        category: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """
        Get notes from working memory.
        
        Args:
            category: Filter by category (None for all)
            limit: Maximum number of notes to return
            
        Returns:
            List of note dictionaries
        """
        notes = self._notes
        
        if category:
            notes = [n for n in notes if n.category == category]
        
        # Sort by timestamp (newest first)
        notes = sorted(notes, key=lambda n: n.timestamp, reverse=True)
        
        if limit:
            notes = notes[:limit]
        
        return [
            {
                "id": note.id,
                "content": note.content,
                "category": note.category,
                "timestamp": note.timestamp,
            }
            for note in notes
        ]
    
    def search_notes(self, query: str) -> List[Dict[str, Any]]:
        """
        Search notes by content.
        
        Args:
            query: Search query
            
        Returns:
            List of matching notes
        """
        query_lower = query.lower()
        matching = [
            note for note in self._notes
            if query_lower in note.content.lower()
            or query_lower in note.category.lower()
        ]
        
        # Sort by timestamp (newest first)
        matching = sorted(matching, key=lambda n: n.timestamp, reverse=True)
        
        return [
            {
                "id": note.id,
                "content": note.content,
                "category": note.category,
                "timestamp": note.timestamp,
            }
            for note in matching
        ]
    
    def delete_note(self, note_id: str) -> bool:
        """
        Delete a note by ID.
        
        Args:
            note_id: ID of note to delete
            
        Returns:
            True if deleted, False if not found
        """
        for i, note in enumerate(self._notes):
            if note.id == note_id:
                del self._notes[i]
                self.logger.debug("Note deleted", note_id=note_id)
                return True
        return False
    
    def clear_category(self, category: str) -> int:
        """
        Clear all notes in a category.
        
        Args:
            category: Category to clear
            
        Returns:
            Number of notes deleted
        """
        original_count = len(self._notes)
        self._notes = [n for n in self._notes if n.category != category]
        deleted = original_count - len(self._notes)
        
        self.logger.debug("Category cleared", category=category, deleted=deleted)
        return deleted
    
    def clear_all(self) -> None:
        """Clear all working memory."""
        self._notes.clear()
        self.logger.debug("All working memory cleared")
    
    async def save(self) -> None:
        """
        Save working memory to file.
        
        This saves to a JSON file for persistence across sessions.
        """
        # Throttle saves
        current_time = time.time()
        if current_time - self._last_save < self.save_interval:
            return
        
        try:
            data = {
                "saved_at": current_time,
                "notes": [
                    {
                        "id": note.id,
                        "content": note.content,
                        "category": note.category,
                        "timestamp": note.timestamp,
                    }
                    for note in self._notes
                ],
            }
            
            # Write atomically
            temp_file = self._file_path.with_suffix('.tmp')
            with open(temp_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2)
            temp_file.replace(self._file_path)
            
            self._last_save = current_time
            self.logger.debug("Working memory saved", note_count=len(self._notes))
            
        except Exception as e:
            self.logger.error("Failed to save working memory", error=str(e))
    
    async def load(self) -> None:
        """Load working memory from file."""
        try:
            if not self._file_path.exists():
                return
            
            with open(self._file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Restore notes
            self._notes = [
                Note(
                    id=note_data["id"],
                    content=note_data["content"],
                    category=note_data["category"],
                    timestamp=note_data["timestamp"],
                )
                for note_data in data.get("notes", [])
            ]
            
            self.logger.debug("Working memory loaded", note_count=len(self._notes))
            
        except Exception as e:
            self.logger.error("Failed to load working memory", error=str(e))
    
    def get_categories(self) -> List[str]:
        """Get list of all categories with notes."""
        return list(set(note.category for note in self._notes))
    
    def get_stats(self) -> Dict[str, Any]:
        """Get working memory statistics."""
        categories = {}
        for note in self._notes:
            categories[note.category] = categories.get(note.category, 0) + 1
        
        return {
            "total_notes": len(self._notes),
            "categories": categories,
            "file_path": str(self._file_path),
        }
