"""
Long-term Memory
================

File-backed persistent memory stored in Markdown files.

This layer stores curated, important information that should persist
across sessions. It's organized into:
- MEMORY.md: Curated decisions, preferences, and knowledge
- daily/YYYY-MM-DD.md: Daily logs and session transcripts

Characteristics:
- Persistent (file-based)
- Human-readable (Markdown)
- Searchable
- Manually curated (MEMORY.md)
- Automatic daily logs
"""

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.utils.logger import get_logger


class LongTermMemory:
    """
    Long-term file-backed memory.
    
    This stores important information in Markdown files:
    - MEMORY.md: Curated long-term memory
    - daily/YYYY-MM-DD.md: Daily activity logs
    
    Usage:
        memory = LongTermMemory("./memory")
        await memory.initialize()
        
        # Add to curated memory
        await memory.append_to_memory("## Important Decision\n\nWe will use PostgreSQL.")
        
        # Log to daily
        await memory.log_to_today("Started project X")
        
        # Search
        results = memory.search("PostgreSQL")
    """
    
    def __init__(self, memory_dir: str = "./memory"):
        """
        Initialize long-term memory.
        
        Args:
            memory_dir: Directory for memory files
        """
        self.memory_dir = Path(memory_dir)
        self.logger = get_logger(__name__, component="long_term_memory")
        
        self._memory_file = self.memory_dir / "MEMORY.md"
        self._daily_dir = self.memory_dir / "daily"
        self._initialized = False
    
    async def initialize(self) -> None:
        """Initialize long-term memory storage."""
        if self._initialized:
            return
        
        self.logger.debug("Initializing long-term memory")
        
        # Create directories
        self.memory_dir.mkdir(parents=True, exist_ok=True)
        self._daily_dir.mkdir(parents=True, exist_ok=True)
        
        # Create MEMORY.md if it doesn't exist
        if not self._memory_file.exists():
            await self._create_memory_template()
        
        self._initialized = True
    
    async def _create_memory_template(self) -> None:
        """Create initial MEMORY.md with template."""
        template = """# Long-Term Memory

This file contains curated, important information that persists across sessions.
It is maintained manually and contains:

- Key decisions and commitments
- Recurring preferences
- Important learnings
- Project context

---

## How to Use This File

1. **Decisions**: Document important decisions with context
2. **Preferences**: Note user preferences that should persist
3. **Learnings**: Capture important insights
4. **Context**: Maintain project and domain context

---

## Decisions

<!-- Important decisions go here -->

## Preferences

<!-- Recurring preferences go here -->

## Learnings

<!-- Important learnings go here -->

## Context

<!-- Project and domain context goes here -->

---
*Last updated: {date}*
""".format(date=datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        
        await self._write_file(self._memory_file, template)
        self.logger.info("Created MEMORY.md template")
    
    async def append_to_memory(self, content: str) -> None:
        """
        Append content to MEMORY.md.
        
        Args:
            content: Markdown content to append
        """
        # Read existing content
        existing = await self._read_file(self._memory_file)
        
        # Append new content
        updated = existing + "\n\n" + content + "\n"
        
        # Update timestamp
        updated = re.sub(
            r'\*Last updated: .*\*',
            f"*Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*",
            updated,
        )
        
        await self._write_file(self._memory_file, updated)
        self.logger.debug("Content appended to MEMORY.md")
    
    async def add_preference(self, preference: str, category: str = "general") -> None:
        """
        Add a preference to MEMORY.md.
        
        Args:
            preference: Preference description
            category: Preference category
        """
        content = f"""### {category.title()} Preference ({datetime.now().strftime("%Y-%m-%d")})

{preference}
"""
        await self.append_to_memory(content)
    
    def search(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Search MEMORY.md for relevant content.
        
        This is a simple text search. For semantic search, use RAG.
        
        Args:
            query: Search query
            limit: Maximum results
            
        Returns:
            List of matching sections
        """
        content = self._read_file_sync(self._memory_file)
        query_lower = query.lower()
        
        # Split into sections (by ## headers)
        sections = re.split(r'\n## ', content)
        
        results = []
        for section in sections:
            if query_lower in section.lower():
                # Extract title
                title_match = re.match(r'(.+)\n', section)
                title = title_match.group(1).strip() if title_match else "Untitled"
                
                results.append({
                    "title": title,
                    "content": section[:500],  # First 500 chars
                    "relevance": "high" if query_lower in title.lower() else "medium",
                })
        
        return results[:limit]
    
    async def log_to_today(self, event: str, level: str = "info") -> None:
        """
        Log an event to today's daily file.
        
        Args:
            event: Event description
            level: Log level (info, warning, error, decision)
        """
        today_file = self._get_today_file()
        
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_entry = f"- [{timestamp}] [{level.upper()}] {event}\n"
        
        # Append to file
        async with open(today_file, 'a', encoding='utf-8') as f:
            await f.write(log_entry)
        
        self.logger.debug("Event logged to daily file", event=event[:50])
    
    def get_today_log_preview(self, lines: int = 20) -> str:
        """
        Get preview of today's log.
        
        Args:
            lines: Number of lines to return
            
        Returns:
            Log content
        """
        today_file = self._get_today_file()
        
        if not today_file.exists():
            return "No log for today yet."
        
        content = self._read_file_sync(today_file)
        all_lines = content.strip().split('\n')
        
        # Get last N lines
        recent_lines = all_lines[-lines:] if len(all_lines) > lines else all_lines
        return '\n'.join(recent_lines)
    
    def get_daily_log(self, date: Optional[datetime] = None) -> str:
        """
        Get the daily log for a specific date.
        
        Args:
            date: Date to get log for (defaults to today)
            
        Returns:
            Log content
        """
        if date is None:
            date = datetime.now()
        
        log_file = self._daily_dir / f"{date.strftime('%Y-%m-%d')}.md"
        
        if not log_file.exists():
            return ""
        
        return self._read_file_sync(log_file)
    
    def _get_today_file(self) -> Path:
        """Get the path to today's daily log file."""
        today = datetime.now().strftime("%Y-%m-%d")
        file_path = self._daily_dir / f"{today}.md"
        
        # Create file with header if it doesn't exist
        if not file_path.exists():
            header = f"# Daily Log - {today}\n\n"
            self._write_file_sync(file_path, header)
        
        return file_path
    
    async def _write_file(self, path: Path, content: str) -> None:
        """Write content to file asynchronously."""
        import aiofiles
        async with aiofiles.open(path, 'w', encoding='utf-8') as f:
            await f.write(content)
    
    def _write_file_sync(self, path: Path, content: str) -> None:
        """Write content to file synchronously."""
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)
    
    async def _read_file(self, path: Path) -> str:
        """Read content from file asynchronously."""
        import aiofiles
        if not path.exists():
            return ""
        async with aiofiles.open(path, 'r', encoding='utf-8') as f:
            return await f.read()
    
    def _read_file_sync(self, path: Path) -> str:
        """Read content from file synchronously."""
        if not path.exists():
            return ""
        with open(path, 'r', encoding='utf-8') as f:
            return f.read()
    
    async def save(self) -> None:
        """Persist any pending changes (no-op for file-based storage)."""
        pass  # All writes are immediate in this implementation
