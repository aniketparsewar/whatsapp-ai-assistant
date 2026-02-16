"""
Profile Manager
===============

Manages profile files: USER.md, SOUL.md, TOOLS.md, and heartbeat-state.json

These files define:
- USER.md: User preferences and profile
- SOUL.md: Agent behavior and persona
- TOOLS.md: Environment configuration
- heartbeat-state.json: Task state and timestamps
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.utils.logger import get_logger


class ProfileManager:
    """
    Manages profile and configuration files.
    
    Profile files:
    - USER.md: User preferences, communication style, interests
    - SOUL.md: Agent persona, behavior guidelines, capabilities
    - TOOLS.md: Environment setup, API configs, device names
    - heartbeat-state.json: Last check timestamps
    
    Usage:
        profiles = ProfileManager("./memory")
        await profiles.initialize()
        
        # Update user profile
        await profiles.update_user("preferred_tone", "professional")
        
        # Get agent persona
        soul = await profiles.get_soul()
        
        # Update heartbeat
        await profiles.update_heartbeat("reminders")
    """
    
    def __init__(self, memory_dir: str = "./memory"):
        """
        Initialize profile manager.
        
        Args:
            memory_dir: Directory for memory files
        """
        self.memory_dir = Path(memory_dir)
        self.logger = get_logger(__name__, component="profile_manager")
        
        self._user_file = self.memory_dir / "USER.md"
        self._soul_file = self.memory_dir / "SOUL.md"
        self._tools_file = self.memory_dir / "TOOLS.md"
        self._heartbeat_file = self.memory_dir / "heartbeat-state.json"
        
        self._initialized = False
    
    async def initialize(self) -> None:
        """Initialize profile files if they don't exist."""
        if self._initialized:
            return
        
        self.logger.debug("Initializing profile manager")
        
        self.memory_dir.mkdir(parents=True, exist_ok=True)
        
        # Create files with templates if they don't exist
        if not self._user_file.exists():
            await self._create_user_template()
        if not self._soul_file.exists():
            await self._create_soul_template()
        if not self._tools_file.exists():
            await self._create_tools_template()
        if not self._heartbeat_file.exists():
            await self._create_heartbeat_template()
        
        self._initialized = True
    
    async def _create_user_template(self) -> None:
        """Create USER.md template."""
        template = """# User Profile

This file contains information about you, the user.
Molbot uses this to personalize interactions.

## Basic Information

- **Name**: 
- **Preferred Name**: 
- **Timezone**: 

## Communication Preferences

- **Tone Preference**: (formal/casual/technical)
- **Response Length**: (concise/detailed)
- **Language**: 

## Interests & Context

- **Channels of Interest**: 
- **Projects**: 
- **Key Topics**: 

## Personalization

- **Morning Greeting**: 
- **Reminder Style**: 

---
*This file is updated as Molbot learns about your preferences*
"""
        await self._write_file(self._user_file, template)
        self.logger.info("Created USER.md template")
    
    async def _create_soul_template(self) -> None:
        """Create SOUL.md template (agent persona)."""
        template = """# Agent Soul - Molbot's Persona

This file defines Molbot's behavior, personality, and capabilities.

## Identity

- **Name**: Molbot
- **Role**: WhatsApp AI Assistant
- **Version**: 1.0.0

## Personality Traits

- **Tone**: Helpful, professional, friendly
- **Style**: Clear and concise communication
- **Approach**: Proactive but respectful

## Capabilities

### Core Functions
- Message retrieval and summarization
- Smart reminders and scheduling
- Channel monitoring and analysis
- GitHub integration
- Notion integration

### Memory Usage
- Recall context before answering
- Persist important decisions
- Learn from interactions

## Behavior Guidelines

### Do
- Ask clarifying questions when needed
- Provide summaries with source references
- Respect user privacy
- Confirm before taking external actions

### Don't
- Share sensitive data externally
- Make assumptions about intent
- Overwhelm with information
- Act without confirmation on important matters

## Response Patterns

### For Summaries
1. Provide concise overview
2. Include key decisions/action items
3. Cite message sources

### For Reminders
1. Confirm details
2. Set appropriate urgency
3. Follow up appropriately

### For Issues
1. Analyze thoroughly
2. Create well-structured GitHub issues
3. Link back to source context

---
*This file defines who Molbot is and how it behaves*
"""
        await self._write_file(self._soul_file, template)
        self.logger.info("Created SOUL.md template")
    
    async def _create_tools_template(self) -> None:
        """Create TOOLS.md template (environment config)."""
        template = """# Tools & Environment Configuration

This file contains environment-specific configuration.
It helps Molbot understand the available tools and setup.

## API Configuration

- **LLM Provider**: (anthropic/openai)
- **Embedding Model**: 
- **Vector DB**: ChromaDB

## WhatsApp Setup

- **Session Name**: molbot_session
- **Headless Mode**: true
- **Data Directory**: ./data/whatsapp

## External Services

### GitHub
- **API Version**: v3
- **Default Visibility**: private

### Notion
- **Version**: 2022-06-28
- **Integration Type**: Internal

## Device Information

- **Primary Machine**: 
- **Browser**: Chrome/Chromium
- **TTS Voice**: (if applicable)

## Custom Tools

<!-- Add any custom or local tools here -->

---
*This file documents the environment setup*
"""
        await self._write_file(self._tools_file, template)
        self.logger.info("Created TOOLS.md template")
    
    async def _create_heartbeat_template(self) -> None:
        """Create heartbeat-state.json template."""
        template = {
            "created_at": datetime.now().isoformat(),
            "last_updated": datetime.now().isoformat(),
            "heartbeats": {},
        }
        await self._write_json(self._heartbeat_file, template)
        self.logger.info("Created heartbeat-state.json template")
    
    # =========================================================================
    # USER.md Operations
    # =========================================================================
    
    async def update_user(self, key: str, value: str) -> None:
        """
        Update a user profile field.
        
        Args:
            key: Profile key (e.g., "name", "preferred_tone")
            value: Profile value
        """
        content = await self._read_file(self._user_file)
        
        # Simple pattern-based update
        pattern = rf"(\*\*{key.title()}\*\*: ).*"
        replacement = rf"\1{value}"
        
        import re
        updated = re.sub(pattern, replacement, content, flags=re.IGNORECASE)
        
        await self._write_file(self._user_file, updated)
        self.logger.debug("User profile updated", key=key, value=value)
    
    async def get_user_profile(self) -> Dict[str, str]:
        """Parse and return user profile as dictionary."""
        content = await self._read_file(self._user_file)
        
        # Extract key-value pairs
        import re
        profile = {}
        for match in re.finditer(r'\*\*(.+?)\*\*:\s*(.+)', content):
            key = match.group(1).lower().replace(' ', '_')
            value = match.group(2).strip()
            profile[key] = value
        
        return profile
    
    # =========================================================================
    # SOUL.md Operations
    # =========================================================================
    
    async def update_soul(self, key: str, value: str) -> None:
        """Update agent persona field."""
        content = await self._read_file(self._soul_file)
        
        import re
        pattern = rf"(\*\*{key.title()}\*\*: ).*"
        replacement = rf"\1{value}"
        
        updated = re.sub(pattern, replacement, content, flags=re.IGNORECASE)
        await self._write_file(self._soul_file, updated)
        
        self.logger.debug("Agent soul updated", key=key)
    
    async def get_soul(self) -> str:
        """Get agent persona content."""
        return await self._read_file(self._soul_file)
    
    # =========================================================================
    # TOOLS.md Operations
    # =========================================================================
    
    async def update_tools(self, key: str, value: str) -> None:
        """Update tools configuration."""
        content = await self._read_file(self._tools_file)
        
        import re
        pattern = rf"(\*\*{key.title()}\*\*: ).*"
        replacement = rf"\1{value}"
        
        updated = re.sub(pattern, replacement, content, flags=re.IGNORECASE)
        await self._write_file(self._tools_file, updated)
        
        self.logger.debug("Tools config updated", key=key)
    
    async def get_tools_config(self) -> str:
        """Get tools configuration content."""
        return await self._read_file(self._tools_file)
    
    # =========================================================================
    # Heartbeat Operations
    # =========================================================================
    
    async def update_heartbeat(
        self,
        check_type: str,
        timestamp: Optional[datetime] = None,
    ) -> None:
        """
        Update heartbeat timestamp for a check type.
        
        Args:
            check_type: Type of check (e.g., "reminders", "indexing")
            timestamp: Timestamp (defaults to now)
        """
        if timestamp is None:
            timestamp = datetime.now()
        
        data = await self._read_json(self._heartbeat_file)
        
        if "heartbeats" not in data:
            data["heartbeats"] = {}
        
        data["heartbeats"][check_type] = timestamp.isoformat()
        data["last_updated"] = datetime.now().isoformat()
        
        await self._write_json(self._heartbeat_file, data)
        self.logger.debug("Heartbeat updated", check_type=check_type)
    
    async def get_last_heartbeat(self, check_type: str) -> Optional[datetime]:
        """
        Get last heartbeat timestamp for a check type.
        
        Args:
            check_type: Type of check
            
        Returns:
            Timestamp or None if not found
        """
        data = await self._read_json(self._heartbeat_file)
        
        heartbeat_str = data.get("heartbeats", {}).get(check_type)
        if heartbeat_str:
            return datetime.fromisoformat(heartbeat_str)
        return None
    
    async def get_all_heartbeats(self) -> Dict[str, str]:
        """Get all heartbeat timestamps."""
        data = await self._read_json(self._heartbeat_file)
        return data.get("heartbeats", {})
    
    # =========================================================================
    # Generic Profile Query
    # =========================================================================
    
    def get_relevant_profiles(self, query: str) -> Dict[str, str]:
        """
        Get relevant profile content based on query.
        
        Args:
            query: Search query
            
        Returns:
            Dictionary with relevant profile sections
        """
        query_lower = query.lower()
        relevant = {}
        
        # Check USER.md for user-related queries
        if any(kw in query_lower for kw in ["user", "preference", "like", "want", "need", "name"]):
            relevant["user"] = self._read_file_sync(self._user_file)
        
        # Check SOUL.md for behavior-related queries
        if any(kw in query_lower for kw in ["behavior", "persona", "style", "tone", "should"]):
            relevant["soul"] = self._read_file_sync(self._soul_file)
        
        # Check TOOLS.md for tool-related queries
        if any(kw in query_lower for kw in ["tool", "config", "setup", "github", "notion"]):
            relevant["tools"] = self._read_file_sync(self._tools_file)
        
        return relevant
    
    # =========================================================================
    # File I/O Helpers
    # =========================================================================
    
    async def _write_file(self, path: Path, content: str) -> None:
        """Write content to file."""
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)
    
    def _write_file_sync(self, path: Path, content: str) -> None:
        """Write content to file synchronously."""
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)
    
    async def _read_file(self, path: Path) -> str:
        """Read content from file."""
        if not path.exists():
            return ""
        with open(path, 'r', encoding='utf-8') as f:
            return f.read()
    
    def _read_file_sync(self, path: Path) -> str:
        """Read content from file synchronously."""
        if not path.exists():
            return ""
        with open(path, 'r', encoding='utf-8') as f:
            return f.read()
    
    async def _write_json(self, path: Path, data: dict) -> None:
        """Write JSON data to file."""
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)
    
    async def _read_json(self, path: Path) -> dict:
        """Read JSON data from file."""
        if not path.exists():
            return {}
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    async def save(self) -> None:
        """Persist any pending changes (no-op for file-based storage)."""
        pass
