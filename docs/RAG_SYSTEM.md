# RAG System Guide

This guide explains Molbot's Retrieval Augmented Generation (RAG) system.

## What is RAG?

RAG enhances LLM responses by retrieving relevant context from a knowledge base before generating answers. This allows the agent to:

- Answer questions about specific conversations
- Reference past messages accurately
- Provide context-aware summaries
- Ground responses in actual data

## Architecture

```
Messages → Embeddings → Vector DB ← Query Embedding ← User Query
                                          ↓
                                    Similarity Search
                                          ↓
                                    Retrieved Context → LLM
```

## Components

### 1. Embedding Generator

Converts text to vector embeddings using OpenAI's API.

```python
from src.rag.embeddings import EmbeddingGenerator

generator = EmbeddingGenerator(config)
await generator.initialize()

embeddings = await generator.embed(["text to embed"])
```

### 2. Vector Store

ChromaDB-based storage for embeddings.

```python
from src.rag.vector_store import VectorStore

store = VectorStore(config)
await store.initialize()

# Add messages
await store.add_messages("channel_id", messages)

# Search
results = await store.search("query", channel_id="channel_id")
```

### 3. Message Indexer

Periodically indexes new messages.

```python
from src.rag.indexer import MessageIndexer

indexer = MessageIndexer(config, vector_store, whatsapp_client)
await indexer.start()  # Starts periodic indexing
```

### 4. Context Retriever

High-level interface for retrieving context.

```python
from src.rag.retriever import ContextRetriever

retriever = ContextRetriever(config, vector_store)

# Retrieve context
context = await retriever.retrieve(
    "What was discussed about the API?",
    channel_id="project-alpha"
)
```

## Usage Examples

### Basic Search

```python
# Search all channels
results = await vector_store.search("deployment schedule")

# Search specific channel
results = await vector_store.search(
    "deployment schedule",
    channel_id="project-alpha"
)
```

### Time-bounded Search

```python
from datetime import datetime, timedelta

# Search last 24 hours
since = datetime.now() - timedelta(hours=24)
results = await vector_store.search(
    "urgent issues",
    since=since
)
```

### Multi-channel Search

```python
context = await retriever.retrieve_multi_channel(
    "project status",
    channel_ids=["team-alpha", "team-beta"],
    limit_per_channel=5
)
```

### Recent Context

```python
# Get all messages from last 24 hours
context = await retriever.retrieve_recent_context(
    channel_id="announcements",
    hours=24
)
```

## Configuration

```yaml
rag:
  embedding_model: "text-embedding-3-small"
  chroma_persist_dir: "./data/vector_db"
  index_batch_size: 100
  index_interval_minutes: 5
  max_messages_per_channel: 200
  similarity_threshold: 0.7
  top_k_results: 10
```

## How Indexing Works

1. **Trigger**: Runs every `index_interval_minutes`
2. **Fetch**: Gets messages since last index
3. **Embed**: Generates embeddings in batches
4. **Store**: Adds to ChromaDB
5. **Track**: Updates last indexed timestamp

```python
# Manual indexing
await indexer.index_channel("channel_id")

# Index all channels
await indexer.index_all_channels()
```

## Similarity and Distance

- **Similarity**: 1 - distance (higher is better)
- **Threshold**: Only results above `similarity_threshold` are returned
- **Distance Metric**: Cosine similarity

```python
# Result structure
{
    "id": "channel_msg123",
    "content": "message text",
    "metadata": {...},
    "distance": 0.15,      # Lower is closer
    "similarity": 0.85,    # Higher is better
}
```

## Best Practices

### 1. Indexing Strategy

- Index frequently (every 5 minutes)
- Keep window limited (last 200 messages)
- Archive old data periodically

### 2. Query Optimization

```python
# Good queries
"API deployment status"
"Sarah's feedback on the design"
"bugs found in testing"

# Avoid vague queries
"stuff"
"things"
"that thing we talked about"
```

### 3. Context Limits

```python
# Too much context
await retriever.retrieve(query, limit=100)  # Bad

# Appropriate context
await retriever.retrieve(query, limit=10)   # Good
```

## Troubleshooting

### No Results

1. Check if channel is indexed
2. Verify similarity threshold isn't too high
3. Ensure messages exist in time range

### Poor Results

1. Try rephrasing query
2. Check embedding model
3. Verify message quality in index

### Performance Issues

1. Reduce `index_batch_size`
2. Increase `index_interval_minutes`
3. Clear embedding cache periodically

## Advanced: Custom Embeddings

To use a different embedding model:

```python
# In embeddings.py
async def embed(self, texts: List[str]) -> List[List[float]]:
    # Use local model instead of OpenAI
    from sentence_transformers import SentenceTransformer
    model = SentenceTransformer('all-MiniLM-L6-v2')
    return model.encode(texts).tolist()
```

## Monitoring

```python
# Get stats
stats = await vector_store.get_stats()
print(f"Total messages: {stats['total_messages']}")
print(f"Cache size: {stats['embedding_cache']}")
```
