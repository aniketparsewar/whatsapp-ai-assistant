"""
RAG Module (Retrieval Augmented Generation)
===========================================

This module provides semantic search capabilities using a vector database.
It indexes WhatsApp messages and enables context-aware retrieval.

Components:
- VectorStore: ChromaDB wrapper
- Indexer: Periodic message indexing
- Retriever: Context retrieval
- Embeddings: Text embedding generation
"""

from src.rag.vector_store import VectorStore
from src.rag.indexer import MessageIndexer
from src.rag.retriever import ContextRetriever
from src.rag.embeddings import EmbeddingGenerator

__all__ = [
    "VectorStore",
    "MessageIndexer",
    "ContextRetriever",
    "EmbeddingGenerator",
]
