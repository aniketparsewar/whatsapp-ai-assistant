"""
Example 1: Basic Chat
=====================

Demonstrates basic agent interaction without external tools.

Usage:
    python examples/01_basic_chat.py
"""

import asyncio
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.agent.agent import MolbotAgent
from src.memory.memory_manager import MemoryManager
from src.rag.vector_store import VectorStore
from src.scheduler.scheduler import SchedulerService
from src.utils.config import AgentConfig, MemoryConfig, RAGConfig, SchedulerConfig


async def main():
    """Run basic chat example."""
    print("=" * 60)
    print("Molbot - Basic Chat Example")
    print("=" * 60)
    
    # Initialize components
    print("\n[1/3] Initializing memory...")
    memory = MemoryManager(MemoryConfig())
    await memory.initialize()
    
    print("[2/3] Initializing vector store...")
    vector_store = VectorStore(RAGConfig())
    await vector_store.initialize()
    
    print("[3/3] Initializing scheduler...")
    scheduler = SchedulerService(SchedulerConfig())
    await scheduler.initialize()
    
    # Create agent (without MCP servers for this example)
    print("\n[4/3] Creating agent...")
    agent = MolbotAgent(
        settings=AgentConfig(),
        memory_manager=memory,
        vector_store=vector_store,
        scheduler=scheduler,
        whatsapp_server=None,
        github_server=None,
        notion_server=None,
    )
    await agent.initialize()
    
    print("\n" + "=" * 60)
    print("Agent ready! Type 'exit' to quit.")
    print("=" * 60 + "\n")
    
    # Chat loop
    while True:
        user_input = input("You: ").strip()
        
        if user_input.lower() in ["exit", "quit", "bye"]:
            print("\nGoodbye!")
            break
        
        if not user_input:
            continue
        
        try:
            response = await agent.process_message(user_input)
            print(f"\nMolbot: {response}\n")
        except Exception as e:
            print(f"\nError: {e}\n")
    
    # Cleanup
    await agent.shutdown()
    await memory.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
