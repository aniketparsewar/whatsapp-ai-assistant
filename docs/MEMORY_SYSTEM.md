# Memory System Guide

This guide explains Molbot's multi-layered memory system in detail.

## Overview

Molbot uses a 6-layer memory architecture, inspired by human memory:

```
┌─────────────────────────────────────────────────────────────┐
│  Layer          │  Storage      │  Retention    │  Access   │
├─────────────────┼───────────────┼───────────────┼───────────┤
│  Short-term     │  RAM          │  Session      │  Instant  │
│  Working        │  RAM + File   │  Session +    │  Fast     │
│                 │               │  Optional     │           │
│  Long-term      │  Markdown     │  Permanent    │  Medium   │
│  Profile        │  Markdown     │  Permanent    │  Fast     │
│  Task State     │  JSON         │  Permanent    │  Fast     │
│  RAG Index      │  Vector DB    │  Permanent    │  Medium   │
└─────────────────────────────────────────────────────────────┘
```

## Memory Layers

### 1. Short-term Memory

**Purpose**: Current conversation context

**Characteristics:**
- In-memory storage (Python deque)
- Session-only persistence
- Fast access (O(1))
- Automatic cleanup (max capacity)

**Use Cases:**
- Recent conversation history
- Context for multi-turn conversations
- Temporary state during processing

**API:**
```python
# Add message
await memory.add_message(role="user", content="Hello!")

# Get recent
messages = memory.get_conversation_history(limit=10)

# Search
results = memory.short_term.search_messages("keyword")
```

### 2. Working Memory

**Purpose**: Session notes and scratchpad

**Characteristics:**
- In-memory with optional file persistence
- Organized by categories
- Auto-save capability
- Session-scoped

**Use Cases:**
- User preferences discovered during session
- Temporary calculations
- Notes for follow-up

**API:**
```python
# Add note
await memory.add_working_note(
    "User prefers formal tone",
    category="preferences"
)

# Get notes
notes = await memory.get_working_notes(category="preferences")

# Search
results = memory.working.search_notes("formal")
```

### 3. Long-term Memory (MEMORY.md)

**Purpose**: Curated important information

**Characteristics:**
- Human-readable Markdown
- Manually curated
- Permanent persistence
- Semantic organization

**Structure:**
```markdown
# Long-Term Memory

## Decisions
- Important decisions with context

## Preferences  
- Recurring user preferences

## Learnings
- Key insights and learnings

## Context
- Project/domain context
```

**API:**
```python
# Remember decision
await memory.remember_decision(
    "We will use PostgreSQL for the database",
    context="Team decision after evaluation"
)

# Remember preference
await memory.remember_preference(
    "Prefers morning standups at 9am",
    category="scheduling"
)

# Search
results = memory.long_term.search("database")
```

### 4. Profile Memory

**Purpose**: User and agent configuration

**Files:**
- `USER.md`: User preferences, communication style
- `SOUL.md`: Agent behavior, persona
- `TOOLS.md`: Environment configuration

**API:**
```python
# Update user profile
await memory.update_user_profile("timezone", "America/New_York")

# Update agent persona
await memory.update_agent_persona("tone", "professional")

# Get profiles
user = await memory.get_user_profile()
soul = await memory.profile.get_soul()
```

### 5. Task State

**Purpose**: Heartbeat and cron state

**Storage**: `heartbeat-state.json`

**API:**
```python
# Update heartbeat
await memory.update_heartbeat("reminders")

# Get last check
last = await memory.get_last_heartbeat("indexing")
```

### 6. RAG Index

**Purpose**: Semantic search over messages

**Storage**: ChromaDB vector database

**API:**
```python
# Add messages
await vector_store.add_messages(channel_id, messages)

# Search
results = await vector_store.search("project discussion")
```

## Memory Recall Protocol

The MANDATORY recall step before answering:

```python
async def recall_context(self, query):
    """Recall relevant context from all layers."""
    
    # 1. Search MEMORY.md
    long_term = self.long_term.search(query)
    
    # 2. Check today's log
    today = self.long_term.get_today_log_preview()
    
    # 3. Query working memory
    working = self.working.search_notes(query)
    
    # 4. Load short-term history
    short_term = self.short_term.get_recent_messages()
    
    # 5. Load relevant profiles
    profiles = self.profile.get_relevant_profiles(query)
    
    return {
        "long_term": long_term,
        "today_log": today,
        "working": working,
        "conversation": short_term,
        "profiles": profiles,
    }
```

## Best Practices

### What to Store in Long-term Memory

✅ **DO Store:**
- Important decisions
- Recurring preferences
- Key learnings
- Project context

❌ **DON'T Store:**
- Temporary information
- Raw conversation logs (use daily logs)
- Sensitive data without encryption
- Large files

### Memory Hygiene

1. **Review MEMORY.md weekly**: Remove outdated info
2. **Curate daily logs**: Distill into MEMORY.md
3. **Clear working memory**: After each major task
4. **Archive old logs**: After retention period

## Implementation Details

### File Structure

```
memory/
├── MEMORY.md              # Curated long-term
├── USER.md                # User profile
├── SOUL.md                # Agent persona
├── TOOLS.md               # Environment config
├── heartbeat-state.json   # Task state
└── daily/
    ├── 2026-02-16.md
    ├── 2026-02-17.md
    └── ...
```

### Persistence Strategy

| Layer | Persistence | Trigger |
|-------|-------------|---------|
| Short-term | None | - |
| Working | JSON file | Auto-save or manual |
| Long-term | Markdown | Immediate |
| Profile | Markdown | Immediate |
| Task State | JSON | Immediate |
| RAG | ChromaDB | Immediate |

## Troubleshooting

### Memory Not Loading
- Check file permissions
- Verify JSON validity in heartbeat-state.json
- Check disk space

### Performance Issues
- Reduce short_term.max_messages
- Archive old daily logs
- Clear embedding cache

### Data Loss Prevention
- Regular backups of memory/ directory
- Version control for MEMORY.md, USER.md, SOUL.md
- Automated daily backups
