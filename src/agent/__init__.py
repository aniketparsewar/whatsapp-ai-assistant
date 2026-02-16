"""
Agent Module
============

Core agent system that orchestrates all components.

The agent is the central intelligence that:
- Processes user messages
- Classifies intent
- Retrieves context from memory and RAG
- Orchestrates tool usage via MCP
- Generates responses
"""

from src.agent.agent import MolbotAgent
from src.agent.intent_classifier import IntentClassifier
from src.agent.prompt_builder import PromptBuilder

__all__ = [
    "MolbotAgent",
    "IntentClassifier",
    "PromptBuilder",
]
