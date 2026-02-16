# MCP Server Development Guide

This guide explains how to develop new MCP (Model Context Protocol) servers for Molbot.

## What is MCP?

Model Context Protocol (MCP) is a standard for connecting AI assistants to external tools and data sources. It provides:

- Standardized tool definitions
- Type-safe interfaces
- Automatic documentation
- Easy integration

## Creating a New MCP Server

### Step 1: Create Directory Structure

```
src/mcp_servers/your_service/
├── __init__.py
├── server.py       # FastMCP server
└── tools.py        # Tool implementations (optional)
```

### Step 2: Implement the Server

```python
# src/mcp_servers/your_service/server.py

from fastmcp import FastMCP
from src.utils.config import YourServerConfig
from src.utils.logger import get_logger


class YourServer:
    """MCP server for Your Service."""
    
    def __init__(self, config: YourServerConfig):
        self.config = config
        self.logger = get_logger(__name__, component="your_service")
        
        self.mcp = FastMCP("your_service")
        self._client = None
        self._initialized = False
        
        self._register_tools()
    
    def _register_tools(self) -> None:
        """Register MCP tools."""
        
        @self.mcp.tool()
        async def your_tool(param: str) -> dict:
            """
            Tool description.
            
            Args:
                param: Parameter description
                
            Returns:
                Result description
            """
            if not self._client:
                return {"error": "Not initialized"}
            
            # Implementation
            return {"success": True, "result": param}
    
    async def initialize(self) -> None:
        """Initialize the service client."""
        # Set up your client
        self._initialized = True
    
    async def start(self) -> None:
        """Start the MCP server."""
        if not self.config.enabled:
            return
        # Start server
    
    async def stop(self) -> None:
        """Stop the server."""
        pass
    
    async def shutdown(self) -> None:
        """Shutdown."""
        await self.stop()
```

### Step 3: Add Configuration

```python
# src/utils/config.py

class YourServerConfig(BaseSettings):
    """Configuration for Your MCP server."""
    
    model_config = SettingsConfigDict(env_prefix="YOUR_SERVICE_")
    
    enabled: bool = Field(default=True)
    port: int = Field(default=8004)
    host: str = Field(default="127.0.0.1")
    api_key: Optional[str] = Field(default=None)
```

Add to `MCPServersConfig`:

```python
class MCPServersConfig(BaseSettings):
    whatsapp: WhatsAppServerConfig = Field(default_factory=WhatsAppServerConfig)
    github: GitHubServerConfig = Field(default_factory=GitHubServerConfig)
    notion: NotionServerConfig = Field(default_factory=NotionServerConfig)
    your_service: YourServerConfig = Field(default_factory=YourServerConfig)  # Add this
```

### Step 4: Register in Agent

Update `src/agent/agent.py`:

```python
def __init__(self, ..., your_server: Optional[Any] = None):
    # ... existing init ...
    self.your_server = your_server

async def initialize(self) -> None:
    # ... existing init ...
    if self.your_server:
        await self.your_server.initialize()

async def start(self) -> None:
    # ... existing start ...
    if self.your_server:
        await self.your_server.start()
```

### Step 5: Update main.py

Add command-line option:

```python
parser.add_argument(
    "--mode",
    choices=["full", "agent", "whatsapp", "github", "notion", "your_service"],
    # ...
)
```

Add run function:

```python
async def run_your_server(settings: Settings) -> None:
    server = YourServer(settings.mcp_servers.your_service)
    await server.initialize()
    await server.start()
    await _shutdown_event.wait()
    await server.shutdown()
```

## Tool Design Best Practices

### 1. Clear Naming

Use descriptive names:
```python
# Good
async def create_issue(repo: str, title: str) -> dict:

# Avoid
async def do_thing(x: str, y: str) -> dict:
```

### 2. Document Parameters

```python
@self.mcp.tool()
async def search_messages(
    query: str,
    channel_id: str = "",
    limit: int = 50,
) -> list:
    """
    Search for messages.
    
    Args:
        query: Search query string
        channel_id: Optional channel to search in
        limit: Maximum results (default: 50)
        
    Returns:
        List of matching messages
    """
```

### 3. Return Consistent Structures

```python
# Success
return {
    "success": True,
    "data": result,
    "metadata": {...}
}

# Error
return {
    "success": False,
    "error": "Description of what went wrong"
}
```

### 4. Handle Errors Gracefully

```python
@self.mcp.tool()
async def risky_operation() -> dict:
    try:
        result = await self.client.do_something()
        return {"success": True, "result": result}
    except ClientError as e:
        return {"success": False, "error": f"Client error: {e}"}
    except Exception as e:
        self.logger.error("Unexpected error", error=str(e))
        return {"success": False, "error": "Internal error"}
```

## Testing Your Server

Create tests in `tests/test_mcp_servers/test_your_service.py`:

```python
import pytest
from src.mcp_servers.your_service.server import YourServer


@pytest.fixture
async def server():
    config = YourServerConfig(enabled=True)
    server = YourServer(config)
    await server.initialize()
    yield server
    await server.shutdown()


async def test_your_tool(server):
    result = await server.your_tool("test")
    assert result["success"] is True
```

## Example: Simple Weather Server

```python
# src/mcp_servers/weather/server.py

import httpx
from fastmcp import FastMCP


class WeatherServer:
    """MCP server for weather information."""
    
    def __init__(self, config):
        self.config = config
        self.mcp = FastMCP("weather")
        self._register_tools()
    
    def _register_tools(self):
        
        @self.mcp.tool()
        async def get_weather(city: str) -> dict:
            """Get current weather for a city."""
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"https://api.weather.com/v1/current?city={city}",
                    headers={"Authorization": f"Bearer {self.config.api_key}"}
                )
                data = response.json()
                
                return {
                    "success": True,
                    "city": city,
                    "temperature": data["temp"],
                    "conditions": data["conditions"],
                }
        
        @self.mcp.tool()
        async def get_forecast(city: str, days: int = 5) -> dict:
            """Get weather forecast."""
            # Implementation...
            pass
```

## Deployment

### Development

Run server standalone:
```bash
python -m src.mcp_servers.your_service.server
```

### Production

Deploy as separate service:
```bash
# Using Docker
docker run -p 8004:8004 molbot-your-service

# Or using systemd
systemctl start molbot-your-service
```

## Resources

- [MCP Specification](https://modelcontextprotocol.io)
- [FastMCP Documentation](https://github.com/modelcontextprotocol/fastmcp)
- [Example Servers](https://github.com/modelcontextprotocol/servers)
