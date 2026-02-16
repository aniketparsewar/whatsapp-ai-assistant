"""
WhatsApp MCP Server
===================

FastMCP server exposing WhatsApp functionality.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from fastmcp import FastMCP

from src.mcp_servers.whatsapp.tools import WhatsAppTools
from src.utils.config import WhatsAppServerConfig
from src.utils.logger import get_logger


class WhatsAppServer:
    """
    MCP server for WhatsApp integration.
    
    Exposes WhatsApp tools via FastMCP protocol.
    
    Usage:
        server = WhatsAppServer(config)
        await server.initialize()
        await server.start()
    """
    
    def __init__(self, config: WhatsAppServerConfig):
        """
        Initialize WhatsApp MCP server.
        
        Args:
            config: Server configuration
        """
        self.config = config
        self.logger = get_logger(__name__, component="whatsapp_mcp")
        
        # Create FastMCP server
        self.mcp = FastMCP("whatsapp")
        self.tools: Optional[WhatsAppTools] = None
        self._initialized = False
        
        # Register tools
        self._register_tools()
    
    def _register_tools(self) -> None:
        """Register MCP tools."""
        
        @self.mcp.tool()
        async def send_message(to: str, message: str) -> Dict[str, Any]:
            """
            Send a message to a user or group.
            
            Args:
                to: Phone number (with country code) or group ID
                message: Message text to send
                
            Returns:
                Dictionary with success status and message ID
            """
            if not self.tools:
                return {"error": "WhatsApp not initialized"}
            return await self.tools.send_message(to, message)
        
        @self.mcp.tool()
        async def get_messages(
            channel_id: str,
            limit: int = 50,
            since: Optional[str] = None,
        ) -> List[Dict[str, Any]]:
            """
            Get messages from a channel.
            
            Args:
                channel_id: Channel or group ID
                limit: Maximum number of messages (default: 50)
                since: ISO timestamp to get messages after
                
            Returns:
                List of messages with content, sender, and timestamp
            """
            if not self.tools:
                return [{"error": "WhatsApp not initialized"}]
            
            since_dt = datetime.fromisoformat(since) if since else None
            return await self.tools.get_messages(channel_id, limit, since_dt)
        
        @self.mcp.tool()
        async def get_channels() -> List[Dict[str, Any]]:
            """
            Get list of available channels/groups.
            
            Returns:
                List of channels with id, name, and type
            """
            if not self.tools:
                return [{"error": "WhatsApp not initialized"}]
            return await self.tools.get_channels()
        
        @self.mcp.tool()
        async def get_channel_info(channel_id: str) -> Dict[str, Any]:
            """
            Get information about a specific channel.
            
            Args:
                channel_id: Channel ID
                
            Returns:
                Channel details
            """
            if not self.tools:
                return {"error": "WhatsApp not initialized"}
            return await self.tools.get_channel_info(channel_id)
        
        @self.mcp.tool()
        async def join_channel(invite_link: str) -> Dict[str, Any]:
            """
            Join a channel using an invite link.
            
            Args:
                invite_link: WhatsApp invite link (https://chat.whatsapp.com/...)
                
            Returns:
                Result of join operation
            """
            if not self.tools:
                return {"error": "WhatsApp not initialized"}
            return await self.tools.join_channel(invite_link)
    
    async def initialize(self) -> None:
        """Initialize the server and WhatsApp client."""
        if self._initialized:
            return
        
        self.logger.info("Initializing WhatsApp MCP server...")
        
        # Initialize WhatsApp client (placeholder)
        # In real implementation, this would use playwright or whatsapp-web.js
        whatsapp_client = None  # Placeholder
        
        self.tools = WhatsAppTools(whatsapp_client)
        self._initialized = True
        
        self.logger.info("WhatsApp MCP server initialized")
    
    async def start(self) -> None:
        """Start the MCP server."""
        if not self.config.enabled:
            self.logger.info("WhatsApp server disabled")
            return
        
        self.logger.info(
            f"Starting WhatsApp MCP server on {self.config.host}:{self.config.port}"
        )
        
        # Start FastMCP server
        # In production, this would run as a separate process/service
        # await self.mcp.run(transport="sse", host=self.config.host, port=self.config.port)
    
    async def stop(self) -> None:
        """Stop the MCP server."""
        self.logger.info("Stopping WhatsApp MCP server...")
        # Cleanup
    
    async def shutdown(self) -> None:
        """Shutdown the server."""
        await self.stop()
        self._initialized = False
    
    # Direct access methods for agent
    
    async def send_message(self, to: str, message: str) -> Dict[str, Any]:
        """Direct access: send message."""
        if self.tools:
            return await self.tools.send_message(to, message)
        return {"error": "Not initialized"}
    
    async def get_messages(
        self,
        channel_id: str,
        limit: int = 50,
        since: Optional[datetime] = None,
    ) -> List[Dict[str, Any]]:
        """Direct access: get messages."""
        if self.tools:
            return await self.tools.get_messages(channel_id, limit, since)
        return []
    
    async def get_channels(self) -> List[Dict[str, Any]]:
        """Direct access: get channels."""
        if self.tools:
            return await self.tools.get_channels()
        return []
