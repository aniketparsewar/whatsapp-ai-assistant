# Molbot - WhatsApp AI Assistant 🤖

[![CI](https://github.com/aniketparsewar/whatsapp-ai-assistant/actions/workflows/ci.yml/badge.svg)](https://github.com/aniketparsewar/whatsapp-ai-assistant/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

> A sophisticated AI-powered WhatsApp assistant built with an agent-based architecture, featuring RAG knowledge base, multi-layered memory system, and MCP tool integration.

**🌟 Star us on GitHub — it motivates us a lot!**

## 📚 Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Project Structure](#project-structure)
- [Features](#features)
- [Quick Start](#quick-start)
- [Memory System](#memory-system)
- [RAG System](#rag-system)
- [MCP Tools](#mcp-tools)
- [Configuration](#configuration)
- [Development](#development)
- [Educational Guide](#educational-guide)

---

## Overview

Molbot is an intelligent WhatsApp assistant that acts as a personal productivity companion. It can:

- 📱 **Retrieve & Summarize**: Fetch messages from channels and provide summaries with draft replies
- ⏰ **Schedule Reminders**: Set up reminders for tasks like sending emails
- 🔄 **Automated Messaging**: Schedule recurring messages to groups
- 🔧 **GitHub Integration**: Scan channels for issues and create GitHub repositories/issues
- 📝 **Notion Integration**: Create Notion pages summarizing channel discussions

### Core Philosophy

This project demonstrates how to build production-ready AI assistants with:
- **Modular Architecture**: Clean separation of concerns
- **Extensible Design**: Easy to add new tools and capabilities
- **Educational Value**: Extensive comments and clear structure for learning

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           USER INTERFACE LAYER                              │
│                     (WhatsApp Web / WhatsApp API)                           │
└─────────────────────────────────┬───────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                              AGENT LAYER                                    │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐ │
│  │   Intent    │  │   Memory    │  │    RAG      │  │   Tool Orchestrator │ │
│  │  Classifier │  │   Manager   │  │   Engine    │  │                     │ │
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────────────┘ │
│         │                │                │                    │            │
│         └────────────────┴────────────────┴────────────────────┘            │
│                                    │                                        │
│                                    ▼                                        │
│                          ┌─────────────────┐                                │
│                          │  LLM Processor  │                                │
│                          │ (Claude/OpenAI) │                                │
│                          └─────────────────┘                                │
└─────────────────────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                              TOOLS LAYER (MCP)                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐ │
│  │   WhatsApp   │  │    GitHub    │  │    Notion    │  │    Scheduler     │ │
│  │    Server    │  │    Server    │  │    Server    │  │     Server       │ │
│  └──────────────┘  └──────────────┘  └──────────────┘  └──────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                            DATA LAYER                                       │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐ │
│  │  Vector DB   │  │  Memory DB   │  │  Session DB  │  │   Config Files   │ │
│  │  (ChromaDB)  │  │  (SQLite)    │  │  (SQLite)    │  │   (Markdown)     │ │
│  └──────────────┘  └──────────────┘  └──────────────┘  └──────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Data Flow

```
1. User sends message via WhatsApp
         │
         ▼
2. WhatsApp Server receives message
         │
         ▼
3. Agent Layer processes:
   - Intent Classification: What does the user want?
   - Memory Retrieval: What do we know about this context?
   - RAG Query: Is knowledge base relevant?
         │
         ▼
4. LLM generates response/plan
         │
         ▼
5. Tool Orchestrator executes required tools
         │
         ▼
6. Response sent back to user
         │
         ▼
7. Memory Layer updates (if needed)
```

---

## Project Structure

```
Molbot-Scratch/
│
├── 📁 src/                          # Source code
│   ├── 📁 agent/                    # Core agent system
│   │   ├── __init__.py
│   │   ├── agent.py                 # Main agent orchestrator
│   │   ├── intent_classifier.py     # Intent classification
│   │   └── prompt_builder.py        # Prompt construction
│   │
│   ├── 📁 memory/                   # Memory layer implementation
│   │   ├── __init__.py
│   │   ├── memory_manager.py        # Unified memory interface
│   │   ├── short_term.py            # Conversation context
│   │   ├── working_memory.py        # Session notes
│   │   ├── long_term.py             # File-backed memory
│   │   └── profile_manager.py       # USER.md, SOUL.md, TOOLS.md
│   │
│   ├── 📁 rag/                      # RAG (Retrieval Augmented Generation)
│   │   ├── __init__.py
│   │   ├── vector_store.py          # ChromaDB wrapper
│   │   ├── indexer.py               # Channel message indexer
│   │   ├── retriever.py             # Context retrieval
│   │   └── embeddings.py            # Embedding generation
│   │
│   ├── 📁 mcp_servers/              # MCP (Model Context Protocol) servers
│   │   ├── 📁 whatsapp/             # WhatsApp MCP server
│   │   │   ├── __init__.py
│   │   │   ├── server.py            # FastMCP server
│   │   │   ├── client.py            # WhatsApp Web client
│   │   │   └── tools.py             # WhatsApp tool definitions
│   │   │
│   │   ├── 📁 github/               # GitHub MCP server
│   │   │   ├── __init__.py
│   │   │   ├── server.py            # FastMCP server
│   │   │   └── tools.py             # GitHub API tools
│   │   │
│   │   └── 📁 notion/               # Notion MCP server
│   │       ├── __init__.py
│   │       ├── server.py            # FastMCP server
│   │       └── tools.py             # Notion API tools
│   │
│   ├── 📁 scheduler/                # Cron/heartbeat system
│   │   ├── __init__.py
│   │   ├── scheduler.py             # APScheduler wrapper
│   │   ├── heartbeat.py             # Periodic checks
│   │   └── cron_jobs.py             # Job definitions
│   │
│   └── 📁 utils/                    # Utilities
│       ├── __init__.py
│       ├── config.py                # Configuration loader
│       ├── logger.py                # Logging setup
│       └── helpers.py               # Helper functions
│
├── 📁 memory/                       # Memory storage (git-tracked)
│   ├── MEMORY.md                    # Curated long-term memory
│   ├── USER.md                      # User preferences & profile
│   ├── SOUL.md                      # Agent behavior & persona
│   ├── TOOLS.md                     # Environment configuration
│   ├── heartbeat-state.json         # Heartbeat check timestamps
│   └── 📁 daily/                    # Daily log files
│       └── 2026-02-16.md            # Example daily log
│
├── 📁 config/                       # Configuration files
│   ├── .env.example                 # Environment variables template
│   ├── settings.yaml                # Application settings
│   └── mcp_config.json              # MCP server configuration
│
├── 📁 docs/                         # Documentation
│   ├── ARCHITECTURE.md              # Detailed architecture docs
│   ├── MEMORY_SYSTEM.md             # Memory system guide
│   ├── RAG_SYSTEM.md                # RAG implementation guide
│   ├── MCP_GUIDE.md                 # MCP server development guide
│   └── API_REFERENCE.md             # API documentation
│
├── 📁 examples/                     # Example usage & tutorials
│   ├── 01_basic_chat.py             # Basic conversation
│   ├── 02_memory_usage.py           # Working with memory
│   ├── 03_rag_queries.py            # Using RAG
│   ├── 04_github_integration.py     # GitHub tools
│   ├── 05_notion_integration.py     # Notion tools
│   └── 06_scheduling.py             # Scheduling & reminders
│
├── 📁 tests/                        # Test suite
│   ├── __init__.py
│   ├── conftest.py                  # Pytest configuration
│   ├── test_agent.py
│   ├── test_memory.py
│   ├── test_rag.py
│   └── test_mcp_servers/
│       ├── test_whatsapp.py
│       ├── test_github.py
│       └── test_notion.py
│
├── 📁 data/                         # Runtime data (git-ignored)
│   ├── 📁 vector_db/                # ChromaDB storage
│   ├── 📁 sessions/                 # Session databases
│   └── 📁 logs/                     # Application logs
│
├── main.py                          # Application entry point
├── requirements.txt                 # Python dependencies
├── pyproject.toml                   # Modern Python project config
├── .gitignore                       # Git ignore rules
└── README.md                        # This file
```

---

## Features

### 1. 💬 Channel Message Retrieval & Summarization

**User Request**: *"Go to #project-alpha channel and retrieve messages from the past 24 hours, summarize them, and draft my reply."*

**System Flow**:
1. Intent classifier identifies: `retrieve_messages`, `summarize`, `draft_reply`
2. WhatsApp MCP tool fetches messages from specified channel
3. RAG system indexes messages if not already indexed
4. LLM generates summary and suggested reply
5. Response presented to user for approval

### 2. ⏰ Smart Reminders

**User Request**: *"Schedule a reminder for me to send an email in the next five minutes!"*

**System Flow**:
1. Intent: `schedule_reminder`
2. Scheduler creates cron job for 5 minutes later
3. Heartbeat system monitors pending reminders
4. At trigger time: WhatsApp DM sent to user
5. Memory updated with reminder completion status

### 3. 🔄 Automated Group Messaging

**User Request**: *"Welcome to this group. Schedule a message to be posted there every morning at 10 am."*

**System Flow**:
1. Intent: `schedule_recurring_message`
2. Scheduler creates daily cron job at 10:00 AM
3. Working memory stores: "Daily standup message for Group X"
4. Long-term memory logs: Recurring job created
5. Each day at 10 AM: Message posted, confirmation logged

### 4. 🔧 GitHub Issue Creation

**User Request**: *"Scan for any issues in this channel and create a GitHub repository and create a GitHub issue."*

**System Flow**:
1. Intent: `scan_issues`, `create_repo`, `create_issue`
2. RAG retrieves channel context, analyzes for issues
3. GitHub MCP tool creates repository (if needed)
4. Issues created with proper labels and descriptions
5. Memory updated with created issues for tracking

### 5. 📝 Notion Page Creation

**User Request**: *"Create a Notion page summarizing what all has been discussed on this channel."*

**System Flow**:
1. Intent: `create_notion_page`, `summarize_channel`
2. RAG retrieves full channel discussion context
3. LLM generates structured summary
4. Notion MCP tool creates page with proper formatting
5. Memory logs created page URL and content hash

---

## Memory System

Molbot implements a sophisticated 6-layer memory system:

### Memory Layers

| Layer | Storage | Persistence | Use Case |
|-------|---------|-------------|----------|
| **Short-term** | In-memory dict | Session only | Current conversation context |
| **Working** | In-memory + file | Session + optional save | Ad-hoc notes, scratchpad |
| **Long-term** | Markdown files | Permanent | Curated knowledge, decisions |
| **Profile** | Markdown files | Permanent | User prefs, agent behavior, tools |
| **Task State** | JSON file | Permanent | Heartbeat timestamps, cron state |
| **RAG Index** | Vector DB | Permanent | Semantic search of conversations |

### Memory Files

```
memory/
├── MEMORY.md              # Curated long-term memory (manual curation)
│   ├── Decisions & commitments
│   ├── Recurring preferences
│   ├── Important learnings
│   └── Project context
│
├── USER.md                # User profile
│   ├── Name, preferences
│   ├── Preferred tone
│   ├── Channels of interest
│   └── Communication style
│
├── SOUL.md                # Agent behavior
│   ├── Personality traits
│   ├── Response patterns
│   ├── Ethical guidelines
│   └── Capabilities
│
├── TOOLS.md               # Environment configuration
│   ├── API keys reference
│   ├── Device names
│   ├── TTS voice settings
│   └── External service configs
│
├── heartbeat-state.json   # Task state
│   └── Last check timestamps
│
└── daily/
    └── YYYY-MM-DD.md      # Daily logs
        ├── Raw events
        ├── Running notes
        └── Session transcripts
```

### Memory Recall Flow

```
Before answering:
  1. Search MEMORY.md for relevant context
  2. Check today's daily log (memory/YYYY-MM-DD.md)
  3. Query working memory for session notes
  4. Load short-term conversation history
  5. Only load relevant lines, not entire files
```

---

## RAG System

### Overview

The RAG (Retrieval Augmented Generation) system maintains a searchable vector database of WhatsApp channel conversations.

### Architecture

```
Channel Messages
       │
       ▼
┌──────────────┐
│   Indexer    │  ◄── Runs every N minutes
│  (Periodic)  │
└──────────────┘
       │
       ▼
┌──────────────┐
│  Embeddings  │  ◄── text-embedding-3-small
│  Generation  │
└──────────────┘
       │
       ▼
┌──────────────┐
│  Vector DB   │  ◄── ChromaDB
│  (ChromaDB)  │
└──────────────┘
       ▲
       │
┌──────────────┐
│  Retriever   │  ◄── Semantic search
│   (Query)    │
└──────────────┘
       │
       ▼
    Context
   (for LLM)
```

### Indexing Strategy

- **Window**: Past 200 messages per channel
- **Frequency**: Every 5 minutes (configurable)
- **Metadata**: Channel ID, timestamp, sender, message ID
- **Chunking**: Message-level (individual messages as chunks)

### Retrieval Strategy

- **Top-K**: 10 most relevant chunks
- **Similarity**: Cosine similarity
- **Re-ranking**: Optional cross-encoder re-ranking
- **Filtering**: By channel, time range, sender

---

## MCP Tools

### WhatsApp MCP Server

**Capabilities**:
- `send_message(to, message)` - Send message to user/channel
- `get_messages(channel, limit, since)` - Retrieve messages
- `get_channels()` - List available channels
- `join_channel(invite_link)` - Join a channel/group
- `get_channel_info(channel_id)` - Get channel metadata

### GitHub MCP Server

**Capabilities**:
- `create_repository(name, description, private)` - Create new repo
- `create_issue(repo, title, body, labels)` - Create issue
- `list_issues(repo, state)` - List repository issues
- `update_issue(repo, issue_number, **kwargs)` - Update issue
- `search_code(query)` - Search code across repos

### Notion MCP Server

**Capabilities**:
- `create_page(parent, title, content)` - Create new page
- `append_blocks(page_id, blocks)` - Add content blocks
- `get_page(page_id)` - Retrieve page content
- `search_pages(query)` - Search Notion pages
- `create_database(parent, title, schema)` - Create database

---

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+ (for WhatsApp Web.js)
- Chrome/Chromium browser

### Installation

```bash
# Clone the repository
git clone <repository-url>
cd Molbot-Scratch

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install Playwright for WhatsApp (if using)
playwright install chromium

# Copy environment template
cp config/.env.example config/.env

# Edit config/.env with your credentials
nano config/.env
```

### Configuration

Edit `config/.env`:

```env
# LLM Provider
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
DEFAULT_LLM_PROVIDER=anthropic  # or openai

# WhatsApp
WHATSAPP_SESSION_NAME=molbot_session
WHATSAPP_HEADLESS=true

# GitHub
GITHUB_TOKEN=ghp_...

# Notion
NOTION_TOKEN=secret_...
NOTION_ROOT_PAGE_ID=...

# Vector DB
CHROMA_PERSIST_DIR=./data/vector_db

# Memory
MEMORY_DIR=./memory
```

### Running

```bash
# Start all MCP servers and the main agent
python main.py

# Or start components separately
python -m src.mcp_servers.whatsapp.server
python -m src.mcp_servers.github.server
python -m src.mcp_servers.notion.server
```

### First Run

1. Scan QR code with WhatsApp to authenticate
2. The agent will create initial memory files
3. Review and customize `memory/SOUL.md` and `memory/USER.md`

---

## Configuration

### settings.yaml

```yaml
agent:
  name: "Molbot"
  version: "1.0.0"
  max_context_messages: 20
  
llm:
  provider: "anthropic"  # or "openai"
  model: "claude-3-5-sonnet-20241022"
  temperature: 0.7
  max_tokens: 4096

memory:
  short_term_ttl: 3600  # 1 hour
  working_memory_auto_save: true
  daily_log_retention_days: 30

rag:
  embedding_model: "text-embedding-3-small"
  index_batch_size: 100
  index_interval_minutes: 5
  max_messages_per_channel: 200
  similarity_threshold: 0.7

scheduler:
  heartbeat_interval_seconds: 60
  max_concurrent_jobs: 10

mcp_servers:
  whatsapp:
    enabled: true
    port: 8001
  github:
    enabled: true
    port: 8002
  notion:
    enabled: true
    port: 8003
```

---

## Development

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test file
pytest tests/test_memory.py -v
```

### Adding a New MCP Server

1. Create directory: `src/mcp_servers/new_service/`
2. Implement `server.py` with FastMCP
3. Define tools in `tools.py`
4. Register in `mcp_config.json`
5. Add tests in `tests/test_mcp_servers/`

See `docs/MCP_GUIDE.md` for detailed instructions.

### Code Style

```bash
# Format code
black src/ tests/

# Check types
mypy src/

# Lint
ruff check src/ tests/
```

---

## Educational Guide

This repository is designed as a learning resource. Here's how to navigate it:

### Learning Path

1. **Start with Architecture** (`docs/ARCHITECTURE.md`)
   - Understand the overall system design
   - Learn about agent-based systems

2. **Explore Memory System** (`docs/MEMORY_SYSTEM.md`)
   - See how multi-layered memory works
   - Understand persistence strategies

3. **Study RAG Implementation** (`docs/RAG_SYSTEM.md`)
   - Learn about vector databases
   - Understand embedding-based retrieval

4. **Build MCP Servers** (`docs/MCP_GUIDE.md`)
   - Learn the Model Context Protocol
   - Create your own integrations

5. **Run Examples** (`examples/`)
   - `01_basic_chat.py` - Get familiar with the agent
   - `02_memory_usage.py` - Practice with memory
   - `03_rag_queries.py` - Experiment with RAG
   - `04-06` - Integration examples

### Key Design Patterns

1. **Agent Pattern**: Central orchestrator with tool use
2. **MCP Protocol**: Standardized tool interface
3. **Layered Memory**: Multiple persistence levels
4. **RAG**: Retrieval-augmented generation
5. **Event-Driven**: Async message processing

---

## License

MIT License - See LICENSE file

## Contributing

Contributions welcome! Please read `CONTRIBUTING.md` first.

---

**Built with ❤️ for learning and productivity**
