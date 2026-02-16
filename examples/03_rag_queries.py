"""
Example 3: RAG Queries
======================

Demonstrates vector search and context retrieval.

Usage:
    python examples/03_rag_queries.py
"""

import asyncio
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.rag.vector_store import VectorStore
from src.rag.retriever import ContextRetriever
from src.utils.config import RAGConfig


async def main():
    """Run RAG example."""
    print("=" * 60)
    print("Molbot - RAG Queries Example")
    print("=" * 60)
    
    # Initialize vector store
    config = RAGConfig()
    vector_store = VectorStore(config)
    await vector_store.initialize()
    
    print("\n--- Indexing Sample Messages ---")
    
    # Sample messages to index
    sample_messages = [
        {
            "id": "msg_1",
            "content": "Hey team, the API deployment is scheduled for tomorrow at 2pm.",
            "sender": "Sarah",
            "timestamp": datetime.now().isoformat(),
        },
        {
            "id": "msg_2",
            "content": "Great! I'll prepare the release notes and notify the stakeholders.",
            "sender": "Mike",
            "timestamp": datetime.now().isoformat(),
        },
        {
            "id": "msg_3",
            "content": "Don't forget to run the integration tests before deploying.",
            "sender": "Alex",
            "timestamp": datetime.now().isoformat(),
        },
        {
            "id": "msg_4",
            "content": "The database migration scripts are ready in the repo.",
            "sender": "Sarah",
            "timestamp": datetime.now().isoformat(),
        },
        {
            "id": "msg_5",
            "content": "Has anyone reviewed the new authentication module?",
            "sender": "Mike",
            "timestamp": datetime.now().isoformat(),
        },
    ]
    
    # Index messages
    await vector_store.add_messages("project-alpha", sample_messages)
    print(f"Indexed {len(sample_messages)} messages")
    
    # Show stats
    stats = await vector_store.get_stats()
    print(f"\nVector store stats:")
    print(f"  Total messages: {stats['total_messages']}")
    print(f"  Embedding model: {stats['embedding_model']}")
    
    print("\n--- Semantic Search ---")
    
    # Create retriever
    retriever = ContextRetriever(config, vector_store)
    
    # Search queries
    queries = [
        "When is the deployment?",
        "database migration",
        "tests and QA",
        "authentication review",
    ]
    
    for query in queries:
        print(f"\nQuery: '{query}'")
        results = await retriever.retrieve(query, channel_id="project-alpha")
        
        print(f"  Found {results['results_count']} results:")
        for i, source in enumerate(results['sources'][:3], 1):
            print(f"    {i}. {source['sender']}: {source['similarity']:.2f} similarity")
    
    print("\n--- Context Retrieval ---")
    
    # Retrieve full context
    context = await retriever.retrieve(
        "What do we need to do before deployment?",
        channel_id="project-alpha",
    )
    
    print(f"\nRetrieved context:")
    print(context['context_text'][:500] + "..." if len(context['context_text']) > 500 else context['context_text'])
    
    print("\n" + "=" * 60)
    print("RAG example completed!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
