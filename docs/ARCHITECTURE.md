# Architecture Documentation

This document provides a detailed explanation of Molbot's architecture.

## System Overview

Molbot is built on an **agent-based architecture** with the following principles:

1. **Separation of Concerns**: Each component has a specific responsibility
2. **Modularity**: Components can be developed, tested, and deployed independently
3. **Extensibility**: New tools and capabilities can be added easily
4. **Observability**: Comprehensive logging and monitoring

## Component Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              USER INTERFACE                                   │
│                           (WhatsApp Messages)                                 │
└──────────────────────────────────┬──────────────────────────────────────────┘
                                   │
                                   ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                                AGENT CORE                                     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌─────────────────┐  │
│  │    Intent    │  │    Memory    │  │     RAG      │  │  LLM Processor  │  │
│  │  Classifier  │→ │   Manager    │→ │  Retriever   │→ │                 │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  └─────────────────┘  │
│         │                 │                 │                   │            │
│         └─────────────────┴─────────────────┴───────────────────┘            │
│                                   │                                          │
│                                   ▼                                          │
│                        ┌─────────────────────┐                               │
│                        │   Tool Orchestrator │                               │
│                        └─────────────────────┘                               │
└───────────────────────────────────┬──────────────────────────────────────────┘
                                    │
                ┌───────────────────┼───────────────────┐
                ▼                   ▼                   ▼
┌─────────────────────┐ ┌─────────────────────┐ ┌─────────────────────┐
│   WhatsApp Server   │ │    GitHub Server    │ │    Notion Server    │
│     (Port 8001)     │ │     (Port 8002)     │ │     (Port 8003)     │
└─────────────────────┘ └─────────────────────┘ └─────────────────────┘
```

## Component Details

### 1. Agent Core

The central orchestrator that coordinates all components.

**Responsibilities:**
- Receive and parse user messages
- Classify intent
- Retrieve context from memory
- Call appropriate tools
- Generate responses

**Key Classes:**
- `MolbotAgent`: Main orchestrator
- `IntentClassifier`: Determines user intent
- `PromptBuilder`: Constructs LLM prompts

### 2. Memory System

Multi-layered memory for different retention needs.

**Layers:**

| Layer | Storage | Use Case |
|-------|---------|----------|
| Short-term | In-memory | Current conversation |
| Working | In-memory + file | Session notes |
| Long-term | Markdown | Curated knowledge |
| Profile | Markdown | User/agent config |
| Task State | JSON | Heartbeat timestamps |

**Key Classes:**
- `MemoryManager`: Unified interface
- `ShortTermMemory`: Conversation history
- `WorkingMemory`: Session scratchpad
- `LongTermMemory`: File-backed storage
- `ProfileManager`: USER.md, SOUL.md, TOOLS.md

### 3. RAG System

Retrieval Augmented Generation for semantic search.

**Components:**
- `VectorStore`: ChromaDB wrapper
- `EmbeddingGenerator`: Text embeddings
- `MessageIndexer`: Periodic indexing
- `ContextRetriever`: Semantic search

**Flow:**
```
Messages → Indexer → Embeddings → ChromaDB
                              ↓
User Query → Embeddings → Similarity Search → Context
```

### 4. MCP Servers

Model Context Protocol servers for external tools.

**WhatsApp Server:**
- Send/receive messages
- Channel management
- Message history

**GitHub Server:**
- Repository operations
- Issue management
- Code search

**Notion Server:**
- Page creation
- Content blocks
- Database operations

### 5. Scheduler

Task scheduling and heartbeat monitoring.

**Components:**
- `SchedulerService`: APScheduler wrapper
- `HeartbeatMonitor`: Periodic checks
- `CronJobManager`: Recurring jobs

## Data Flow

### Example: "Summarize #general messages"

```
1. User sends message
        ↓
2. Agent receives → IntentClassifier
   Intent: "summarize", "retrieve_messages"
        ↓
3. MemoryManager.recall_context()
   - Load conversation history
   - Search working notes
   - Check long-term memory
   - Load profiles
        ↓
4. RAG retrieval (if needed)
   - Search vector store for #general
   - Return relevant messages
        ↓
5. Build prompt with context
        ↓
6. Call WhatsApp.get_messages(#general)
        ↓
7. Build follow-up prompt with results
        ↓
8. LLM generates summary
        ↓
9. Store response in memory
        ↓
10. Send response to user
```

## Design Patterns

### 1. Agent Pattern
The agent is the central decision-maker that coordinates tools and memory.

### 2. MCP Protocol
Standardized interface for tools using Model Context Protocol.

### 3. Layered Memory
Multiple memory layers with different retention characteristics.

### 4. RAG
Retrieval-augmented generation for context-aware responses.

### 5. Event-Driven
Async message processing throughout the system.

## Scalability Considerations

### Current Architecture
- Single-process Python application
- In-memory state with file persistence
- Local vector database (ChromaDB)

### Future Scalability
- **Horizontal**: Split MCP servers to separate processes/containers
- **Database**: Replace SQLite with PostgreSQL
- **Vector DB**: Use managed vector database (Pinecone, Weaviate)
- **Queue**: Add message queue for async processing

## Security

### Data Protection
- API keys in environment variables
- Encryption for sensitive memory
- No external transmission of private data

### Access Control
- WhatsApp session isolation
- Token-based API access
- Configurable tool permissions

## Monitoring

### Logging
- Structured logging with structlog
- Contextual log fields
- Multiple output formats (console, JSON)

### Metrics
- Request latency
- Tool call success rates
- Memory usage
- Vector DB statistics

## Extension Points

### Adding a New MCP Server

1. Create directory: `src/mcp_servers/new_service/`
2. Implement `server.py` with FastMCP
3. Define tools in the server
4. Add configuration to `settings.yaml`
5. Register in agent

### Adding a New Memory Layer

1. Create class inheriting from base memory interface
2. Implement `initialize()`, `save()`, `load()` methods
3. Register in `MemoryManager`

### Adding a New Intent

1. Add pattern to `IntentClassifier.INTENT_PATTERNS`
2. Define required tools in `requires_tools()`
3. Implement tool handler in agent
