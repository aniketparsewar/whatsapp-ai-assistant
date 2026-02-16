"""
GitHub MCP Server
=================

FastMCP server exposing GitHub API functionality.
"""

from typing import Any, Dict, List, Optional

from fastmcp import FastMCP
from github import Github

from src.utils.config import GitHubServerConfig
from src.utils.logger import get_logger


class GitHubServer:
    """
    MCP server for GitHub integration.
    
    Provides tools for:
    - Repository management
    - Issue creation and management
    - Code search
    """
    
    def __init__(self, config: GitHubServerConfig):
        """
        Initialize GitHub MCP server.
        
        Args:
            config: Server configuration
        """
        self.config = config
        self.logger = get_logger(__name__, component="github_mcp")
        
        self.mcp = FastMCP("github")
        self._client: Optional[Github] = None
        self._initialized = False
        
        self._register_tools()
    
    def _register_tools(self) -> None:
        """Register MCP tools."""
        
        @self.mcp.tool()
        async def create_repository(
            name: str,
            description: str = "",
            private: bool = True,
        ) -> Dict[str, Any]:
            """
            Create a new GitHub repository.
            
            Args:
                name: Repository name
                description: Repository description
                private: Whether repository should be private
                
            Returns:
                Repository details
            """
            if not self._client:
                return {"error": "GitHub not initialized"}
            
            try:
                user = self._client.get_user()
                repo = user.create_repo(
                    name=name,
                    description=description,
                    private=private,
                )
                return {
                    "success": True,
                    "name": repo.name,
                    "full_name": repo.full_name,
                    "url": repo.html_url,
                    "private": repo.private,
                }
            except Exception as e:
                return {"error": str(e)}
        
        @self.mcp.tool()
        async def create_issue(
            repo: str,
            title: str,
            body: str = "",
            labels: Optional[List[str]] = None,
        ) -> Dict[str, Any]:
            """
            Create a GitHub issue.
            
            Args:
                repo: Repository name (owner/repo format)
                title: Issue title
                body: Issue description
                labels: List of label names
                
            Returns:
                Issue details
            """
            if not self._client:
                return {"error": "GitHub not initialized"}
            
            try:
                repository = self._client.get_repo(repo)
                issue = repository.create_issue(
                    title=title,
                    body=body,
                    labels=labels or [],
                )
                return {
                    "success": True,
                    "number": issue.number,
                    "title": issue.title,
                    "url": issue.html_url,
                }
            except Exception as e:
                return {"error": str(e)}
        
        @self.mcp.tool()
        async def list_issues(
            repo: str,
            state: str = "open",
        ) -> List[Dict[str, Any]]:
            """
            List issues in a repository.
            
            Args:
                repo: Repository name (owner/repo)
                state: Issue state (open/closed/all)
                
            Returns:
                List of issues
            """
            if not self._client:
                return [{"error": "GitHub not initialized"}]
            
            try:
                repository = self._client.get_repo(repo)
                issues = repository.get_issues(state=state)
                
                return [
                    {
                        "number": issue.number,
                        "title": issue.title,
                        "state": issue.state,
                        "url": issue.html_url,
                    }
                    for issue in issues[:20]
                ]
            except Exception as e:
                return [{"error": str(e)}]
        
        @self.mcp.tool()
        async def search_code(query: str) -> List[Dict[str, Any]]:
            """
            Search code across repositories.
            
            Args:
                query: Search query
                
            Returns:
                List of code matches
            """
            if not self._client:
                return [{"error": "GitHub not initialized"}]
            
            try:
                results = self._client.search_code(query)
                return [
                    {
                        "path": result.path,
                        "repository": result.repository.full_name,
                        "url": result.html_url,
                    }
                    for result in results[:10]
                ]
            except Exception as e:
                return [{"error": str(e)}]
    
    async def initialize(self) -> None:
        """Initialize GitHub client."""
        if self._initialized:
            return
        
        self.logger.info("Initializing GitHub MCP server...")
        
        if self.config.token:
            self._client = Github(self.config.token)
            self._initialized = True
            self.logger.info("GitHub MCP server initialized")
        else:
            self.logger.warning("GitHub token not provided, server will not function")
    
    async def start(self) -> None:
        """Start the MCP server."""
        if not self.config.enabled:
            self.logger.info("GitHub server disabled")
            return
        
        self.logger.info(
            f"Starting GitHub MCP server on {self.config.host}:{self.config.port}"
        )
    
    async def stop(self) -> None:
        """Stop the MCP server."""
        self.logger.info("Stopping GitHub MCP server...")
    
    async def shutdown(self) -> None:
        """Shutdown the server."""
        await self.stop()
        self._initialized = False
