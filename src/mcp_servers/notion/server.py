"""
Notion MCP Server
=================

FastMCP server exposing Notion API functionality.
"""

from typing import Any, Dict, List, Optional

from fastmcp import FastMCP
from notion_client import AsyncClient

from src.utils.config import NotionServerConfig
from src.utils.logger import get_logger


class NotionServer:
    """
    MCP server for Notion integration.
    
    Provides tools for:
    - Page creation and management
    - Database operations
    - Content block operations
    """
    
    def __init__(self, config: NotionServerConfig):
        """
        Initialize Notion MCP server.
        
        Args:
            config: Server configuration
        """
        self.config = config
        self.logger = get_logger(__name__, component="notion_mcp")
        
        self.mcp = FastMCP("notion")
        self._client: Optional[AsyncClient] = None
        self._initialized = False
        
        self._register_tools()
    
    def _register_tools(self) -> None:
        """Register MCP tools."""
        
        @self.mcp.tool()
        async def create_page(
            parent: str,
            title: str,
            content: str = "",
        ) -> Dict[str, Any]:
            """
            Create a new Notion page.
            
            Args:
                parent: Parent page ID or database ID
                title: Page title
                content: Page content (markdown)
                
            Returns:
                Page details
            """
            if not self._client:
                return {"error": "Notion not initialized"}
            
            try:
                # Convert content to Notion blocks
                blocks = self._markdown_to_blocks(content)
                
                page = await self._client.pages.create(
                    parent={"page_id": parent},
                    properties={
                        "title": {
                            "title": [{"text": {"content": title}}]
                        }
                    },
                    children=blocks,
                )
                
                return {
                    "success": True,
                    "id": page["id"],
                    "url": page["url"],
                    "title": title,
                }
            except Exception as e:
                return {"error": str(e)}
        
        @self.mcp.tool()
        async def append_blocks(
            page_id: str,
            blocks: List[Dict[str, Any]],
        ) -> Dict[str, Any]:
            """
            Append blocks to a page.
            
            Args:
                page_id: Page ID
                blocks: List of block objects
                
            Returns:
                Result status
            """
            if not self._client:
                return {"error": "Notion not initialized"}
            
            try:
                await self._client.blocks.children.append(
                    block_id=page_id,
                    children=blocks,
                )
                return {"success": True}
            except Exception as e:
                return {"error": str(e)}
        
        @self.mcp.tool()
        async def get_page(page_id: str) -> Dict[str, Any]:
            """
            Get page content.
            
            Args:
                page_id: Page ID
                
            Returns:
                Page content and metadata
            """
            if not self._client:
                return {"error": "Notion not initialized"}
            
            try:
                page = await self._client.pages.retrieve(page_id=page_id)
                blocks = await self._client.blocks.children.list(block_id=page_id)
                
                return {
                    "page": page,
                    "blocks": blocks["results"],
                }
            except Exception as e:
                return {"error": str(e)}
        
        @self.mcp.tool()
        async def search_pages(query: str) -> List[Dict[str, Any]]:
            """
            Search Notion pages.
            
            Args:
                query: Search query
                
            Returns:
                List of matching pages
            """
            if not self._client:
                return [{"error": "Notion not initialized"}]
            
            try:
                results = await self._client.search(query=query)
                return [
                    {
                        "id": result["id"],
                        "title": result.get("properties", {})
                            .get("title", {})
                            .get("title", [{}])[0]
                            .get("text", {})
                            .get("content", "Untitled"),
                        "url": result["url"],
                    }
                    for result in results["results"]
                ]
            except Exception as e:
                return [{"error": str(e)}]
    
    def _markdown_to_blocks(self, markdown: str) -> List[Dict[str, Any]]:
        """Convert markdown text to Notion blocks."""
        blocks = []
        
        for line in markdown.split('\n'):
            line = line.strip()
            if not line:
                continue
            
            if line.startswith('# '):
                blocks.append({
                    "object": "block",
                    "type": "heading_1",
                    "heading_1": {
                        "rich_text": [{"type": "text", "text": {"content": line[2:]}}]
                    }
                })
            elif line.startswith('## '):
                blocks.append({
                    "object": "block",
                    "type": "heading_2",
                    "heading_2": {
                        "rich_text": [{"type": "text", "text": {"content": line[3:]}}]
                    }
                })
            elif line.startswith('- '):
                blocks.append({
                    "object": "block",
                    "type": "bulleted_list_item",
                    "bulleted_list_item": {
                        "rich_text": [{"type": "text", "text": {"content": line[2:]}}]
                    }
                })
            else:
                blocks.append({
                    "object": "block",
                    "type": "paragraph",
                    "paragraph": {
                        "rich_text": [{"type": "text", "text": {"content": line}}]
                    }
                })
        
        return blocks
    
    async def initialize(self) -> None:
        """Initialize Notion client."""
        if self._initialized:
            return
        
        self.logger.info("Initializing Notion MCP server...")
        
        if self.config.token:
            self._client = AsyncClient(auth=self.config.token)
            self._initialized = True
            self.logger.info("Notion MCP server initialized")
        else:
            self.logger.warning("Notion token not provided, server will not function")
    
    async def start(self) -> None:
        """Start the MCP server."""
        if not self.config.enabled:
            self.logger.info("Notion server disabled")
            return
        
        self.logger.info(
            f"Starting Notion MCP server on {self.config.host}:{self.config.port}"
        )
    
    async def stop(self) -> None:
        """Stop the MCP server."""
        self.logger.info("Stopping Notion MCP server...")
    
    async def shutdown(self) -> None:
        """Shutdown the server."""
        await self.stop()
        self._initialized = False
