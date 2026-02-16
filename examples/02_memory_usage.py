"""
Example 2: Memory Usage
=======================

Demonstrates working with different memory layers.

Usage:
    python examples/02_memory_usage.py
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.memory.memory_manager import MemoryManager
from src.utils.config import MemoryConfig


async def main():
    """Run memory usage example."""
    print("=" * 60)
    print("Molbot - Memory Usage Example")
    print("=" * 60)
    
    # Initialize memory
    memory = MemoryManager(MemoryConfig())
    await memory.initialize()
    
    print("\n--- Short-term Memory ---")
    
    # Add conversation messages
    await memory.add_message("user", "Hello, I'm planning a trip to Japan!")
    await memory.add_message("assistant", "That sounds exciting! When are you planning to go?")
    await memory.add_message("user", "Probably next spring, around April.")
    
    # Get conversation history
    history = memory.get_conversation_history()
    print(f"Conversation history ({len(history)} messages):")
    for msg in history:
        print(f"  [{msg['role']}] {msg['content'][:50]}...")
    
    print("\n--- Working Memory ---")
    
    # Add working notes
    await memory.add_working_note("User interested in Japan travel", category="interests")
    await memory.add_working_note("Timeline: April (spring)", category="timeline")
    
    # Get working notes
    notes = await memory.get_working_notes()
    print(f"Working notes ({len(notes)} notes):")
    for note in notes:
        print(f"  [{note['category']}] {note['content']}")
    
    print("\n--- Memory Recall ---")
    
    # Demonstrate context recall
    context = await memory.recall_context("Japan trip")
    print("Recalled context keys:", list(context.keys()))
    
    print("\n--- Long-term Memory ---")
    
    # Add to long-term memory
    await memory.remember_decision(
        "User prefers to travel in spring (April)",
        context="Japan trip planning conversation"
    )
    print("Decision recorded in long-term memory")
    
    # Add preference
    await memory.remember_preference("Likes Japanese culture", category="interests")
    print("Preference recorded")
    
    # Log event
    await memory.log_event("Had conversation about Japan travel plans", level="info")
    print("Event logged to daily log")
    
    print("\n--- User Profile ---")
    
    # Update user profile
    await memory.update_user_profile("name", "Alex")
    await memory.update_user_profile("interests", "Travel, Japan, Technology")
    
    profile = await memory.get_user_profile()
    print("User profile:")
    for key, value in profile.items():
        print(f"  {key}: {value}")
    
    print("\n" + "=" * 60)
    print("Memory example completed!")
    print("Check the memory/ directory to see the files created.")
    print("=" * 60)
    
    # Cleanup
    await memory.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
