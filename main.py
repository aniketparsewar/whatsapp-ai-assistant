#!/usr/bin/env python3
"""
Molbot - Main Application Entry Point
======================================

This is the main entry point for the Molbot WhatsApp AI Assistant.
It initializes all components: MCP servers, agent system, memory, RAG, and scheduler.

Usage:
    python main.py                    # Run all components
    python main.py --mode agent       # Run only agent
    python main.py --mode whatsapp    # Run only WhatsApp MCP server
    python main.py --mode github      # Run only GitHub MCP server
    python main.py --mode notion      # Run only Notion MCP server

Author: Molbot Team
Version: 1.0.0
"""

import argparse
import asyncio
import signal
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncGenerator

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from src.agent.agent import MolbotAgent
from src.memory.memory_manager import MemoryManager
from src.rag.vector_store import VectorStore
from src.scheduler.scheduler import SchedulerService
from src.utils.config import Settings, get_settings
from src.utils.logger import get_logger

# Import MCP servers
from src.mcp_servers.whatsapp.server import WhatsAppServer
from src.mcp_servers.github.server import GitHubServer
from src.mcp_servers.notion.server import NotionServer


# =============================================================================
# Global state for graceful shutdown
# =============================================================================
_shutdown_event = asyncio.Event()


def _signal_handler(signum: int, frame) -> None:
    """Handle shutdown signals gracefully."""
    logger = get_logger(__name__)
    logger.info(f"Received signal {signum}, initiating shutdown...")
    _shutdown_event.set()


# Register signal handlers
signal.signal(signal.SIGINT, _signal_handler)
signal.signal(signal.SIGTERM, _signal_handler)


# =============================================================================
# Application Lifespan Management
# =============================================================================

@asynccontextmanager
async def app_lifespan(settings: Settings) -> AsyncGenerator[dict, None]:
    """
    Manage the application lifecycle.
    
    This context manager handles:
    1. Initialization of all components
    2. Startup sequence
    3. Running the main loop
    4. Graceful shutdown
    
    Args:
        settings: Application configuration
        
    Yields:
        Dictionary containing all initialized components
    """
    logger = get_logger(__name__)
    logger.info("🚀 Starting Molbot initialization...")
    
    # Initialize components
    components = {}
    
    try:
        # 1. Initialize Memory Manager (must be first - other components depend on it)
        logger.info("📚 Initializing memory system...")
        memory_manager = MemoryManager(settings.memory)
        await memory_manager.initialize()
        components["memory"] = memory_manager
        logger.info("✅ Memory system initialized")
        
        # 2. Initialize Vector Store (RAG system)
        logger.info("🔍 Initializing RAG/Vector store...")
        vector_store = VectorStore(settings.rag)
        await vector_store.initialize()
        components["vector_store"] = vector_store
        logger.info("✅ RAG system initialized")
        
        # 3. Initialize Scheduler
        logger.info("⏰ Initializing scheduler...")
        scheduler = SchedulerService(settings.scheduler)
        await scheduler.initialize()
        components["scheduler"] = scheduler
        logger.info("✅ Scheduler initialized")
        
        # 4. Initialize MCP Servers
        logger.info("🔌 Initializing MCP servers...")
        
        # WhatsApp Server
        whatsapp_server = WhatsAppServer(settings.mcp_servers.whatsapp)
        await whatsapp_server.initialize()
        components["whatsapp_server"] = whatsapp_server
        logger.info("✅ WhatsApp MCP server initialized")
        
        # GitHub Server
        github_server = GitHubServer(settings.mcp_servers.github)
        await github_server.initialize()
        components["github_server"] = github_server
        logger.info("✅ GitHub MCP server initialized")
        
        # Notion Server
        notion_server = NotionServer(settings.mcp_servers.notion)
        await notion_server.initialize()
        components["notion_server"] = notion_server
        logger.info("✅ Notion MCP server initialized")
        
        # 5. Initialize Main Agent (orchestrates everything)
        logger.info("🤖 Initializing agent...")
        agent = MolbotAgent(
            settings=settings.agent,
            memory_manager=memory_manager,
            vector_store=vector_store,
            scheduler=scheduler,
            whatsapp_server=whatsapp_server,
            github_server=github_server,
            notion_server=notion_server,
        )
        await agent.initialize()
        components["agent"] = agent
        logger.info("✅ Agent initialized")
        
        logger.info("🎉 Molbot is ready!")
        
        yield components
        
    finally:
        # Graceful shutdown
        logger.info("🛑 Shutting down Molbot...")
        
        # Shutdown in reverse order of initialization
        shutdown_order = [
            "agent",
            "notion_server",
            "github_server",
            "whatsapp_server",
            "scheduler",
            "vector_store",
            "memory",
        ]
        
        for name in shutdown_order:
            if name in components:
                try:
                    logger.info(f"  Shutting down {name}...")
                    component = components[name]
                    if hasattr(component, 'shutdown'):
                        await component.shutdown()
                    logger.info(f"  ✅ {name} shut down")
                except Exception as e:
                    logger.error(f"  ❌ Error shutting down {name}: {e}")
        
        logger.info("👋 Molbot stopped")


# =============================================================================
# Run Modes
# =============================================================================

async def run_full_application(settings: Settings) -> None:
    """Run all components of the application."""
    async with app_lifespan(settings) as components:
        agent = components["agent"]
        
        # Start the agent (this will also start MCP servers)
        await agent.start()
        
        # Wait for shutdown signal
        logger = get_logger(__name__)
        logger.info("🟢 Molbot is running. Press Ctrl+C to stop.")
        await _shutdown_event.wait()
        
        # Stop the agent
        await agent.stop()


async def run_agent_only(settings: Settings) -> None:
    """Run only the agent component (for testing)."""
    logger = get_logger(__name__)
    
    memory_manager = MemoryManager(settings.memory)
    await memory_manager.initialize()
    
    vector_store = VectorStore(settings.rag)
    await vector_store.initialize()
    
    scheduler = SchedulerService(settings.scheduler)
    await scheduler.initialize()
    
    agent = MolbotAgent(
        settings=settings.agent,
        memory_manager=memory_manager,
        vector_store=vector_store,
        scheduler=scheduler,
        whatsapp_server=None,
        github_server=None,
        notion_server=None,
    )
    await agent.initialize()
    
    logger.info("🤖 Agent running in standalone mode")
    logger.info("   (MCP servers not started)")
    
    # Keep running until shutdown
    await _shutdown_event.wait()
    
    await agent.shutdown()


async def run_whatsapp_server(settings: Settings) -> None:
    """Run only the WhatsApp MCP server."""
    logger = get_logger(__name__)
    logger.info("📱 Starting WhatsApp MCP server only...")
    
    server = WhatsAppServer(settings.mcp_servers.whatsapp)
    await server.initialize()
    await server.start()
    
    logger.info(f"📱 WhatsApp server running on port {settings.mcp_servers.whatsapp.port}")
    
    await _shutdown_event.wait()
    await server.shutdown()


async def run_github_server(settings: Settings) -> None:
    """Run only the GitHub MCP server."""
    logger = get_logger(__name__)
    logger.info("🔧 Starting GitHub MCP server only...")
    
    server = GitHubServer(settings.mcp_servers.github)
    await server.initialize()
    await server.start()
    
    logger.info(f"🔧 GitHub server running on port {settings.mcp_servers.github.port}")
    
    await _shutdown_event.wait()
    await server.shutdown()


async def run_notion_server(settings: Settings) -> None:
    """Run only the Notion MCP server."""
    logger = get_logger(__name__)
    logger.info("📝 Starting Notion MCP server only...")
    
    server = NotionServer(settings.mcp_servers.notion)
    await server.initialize()
    await server.start()
    
    logger.info(f"📝 Notion server running on port {settings.mcp_servers.notion.port}")
    
    await _shutdown_event.wait()
    await server.shutdown()


# =============================================================================
# CLI Interface
# =============================================================================

def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Molbot - WhatsApp AI Assistant",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                    # Run all components
  python main.py --mode agent       # Run only the agent
  python main.py --mode whatsapp    # Run only WhatsApp MCP server
  python main.py --mode github      # Run only GitHub MCP server
  python main.py --mode notion      # Run only Notion MCP server
  python main.py --config custom.yaml  # Use custom config file
        """
    )
    
    parser.add_argument(
        "--mode",
        type=str,
        choices=["full", "agent", "whatsapp", "github", "notion"],
        default="full",
        help="Run mode: full (all components), or individual component",
    )
    
    parser.add_argument(
        "--config",
        type=str,
        default="config/settings.yaml",
        help="Path to configuration file",
    )
    
    parser.add_argument(
        "--env",
        type=str,
        default="config/.env",
        help="Path to environment file",
    )
    
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose logging",
    )
    
    return parser.parse_args()


async def main_async() -> int:
    """Main async entry point."""
    args = parse_args()
    
    # Load settings
    settings = get_settings(
        config_path=args.config,
        env_path=args.env,
        verbose=args.verbose,
    )
    
    # Configure logging
    from src.utils.logger import configure_logging
    configure_logging(verbose=args.verbose)
    
    logger = get_logger(__name__)
    logger.info(f"Starting Molbot in '{args.mode}' mode")
    
    try:
        # Route to appropriate run mode
        if args.mode == "full":
            await run_full_application(settings)
        elif args.mode == "agent":
            await run_agent_only(settings)
        elif args.mode == "whatsapp":
            await run_whatsapp_server(settings)
        elif args.mode == "github":
            await run_github_server(settings)
        elif args.mode == "notion":
            await run_notion_server(settings)
        
        return 0
        
    except Exception as e:
        logger.exception("Fatal error in main loop")
        return 1


def main() -> int:
    """Main entry point."""
    try:
        return asyncio.run(main_async())
    except KeyboardInterrupt:
        print("\nInterrupted by user")
        return 130


# =============================================================================
# Entry Point
# =============================================================================

if __name__ == "__main__":
    sys.exit(main())
