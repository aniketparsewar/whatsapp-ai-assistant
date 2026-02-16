"""
Configuration Management
========================

This module handles all application configuration using Pydantic Settings.
It supports:
- YAML configuration files
- Environment variables
- .env files
- Type validation

The configuration is hierarchical:
1. Default values (in code)
2. YAML config file (settings.yaml)
3. Environment variables
4. .env file

Later sources override earlier ones.
"""

import os
from pathlib import Path
from typing import List, Optional

import yaml
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


# =============================================================================
# MCP Server Configuration
# =============================================================================

class WhatsAppServerConfig(BaseSettings):
    """Configuration for WhatsApp MCP server."""
    
    model_config = SettingsConfigDict(env_prefix="WHATSAPP_")
    
    enabled: bool = Field(default=True, description="Whether the server is enabled")
    port: int = Field(default=8001, description="Server port")
    host: str = Field(default="127.0.0.1", description="Server host")
    session_name: str = Field(default="molbot_session", description="WhatsApp session name")
    headless: bool = Field(default=True, description="Run browser in headless mode")
    data_dir: str = Field(default="./data/whatsapp", description="WhatsApp data directory")


class GitHubServerConfig(BaseSettings):
    """Configuration for GitHub MCP server."""
    
    model_config = SettingsConfigDict(env_prefix="GITHUB_")
    
    enabled: bool = Field(default=True, description="Whether the server is enabled")
    port: int = Field(default=8002, description="Server port")
    host: str = Field(default="127.0.0.1", description="Server host")
    token: Optional[str] = Field(default=None, description="GitHub personal access token")


class NotionServerConfig(BaseSettings):
    """Configuration for Notion MCP server."""
    
    model_config = SettingsConfigDict(env_prefix="NOTION_")
    
    enabled: bool = Field(default=True, description="Whether the server is enabled")
    port: int = Field(default=8003, description="Server port")
    host: str = Field(default="127.0.0.1", description="Server host")
    token: Optional[str] = Field(default=None, description="Notion integration token")
    root_page_id: Optional[str] = Field(default=None, description="Default root page ID")


class MCPServersConfig(BaseSettings):
    """Configuration for all MCP servers."""
    
    whatsapp: WhatsAppServerConfig = Field(default_factory=WhatsAppServerConfig)
    github: GitHubServerConfig = Field(default_factory=GitHubServerConfig)
    notion: NotionServerConfig = Field(default_factory=NotionServerConfig)


# =============================================================================
# Agent Configuration
# =============================================================================

class AgentConfig(BaseSettings):
    """Configuration for the AI agent."""
    
    model_config = SettingsConfigDict(env_prefix="AGENT_")
    
    name: str = Field(default="Molbot", description="Agent name")
    version: str = Field(default="1.0.0", description="Agent version")
    max_context_messages: int = Field(default=20, description="Max conversation history")
    max_tool_calls: int = Field(default=10, description="Max tool calls per request")
    response_timeout: int = Field(default=60, description="Response timeout in seconds")


# =============================================================================
# LLM Configuration
# =============================================================================

class LLMConfig(BaseSettings):
    """Configuration for LLM provider."""
    
    model_config = SettingsConfigDict(env_prefix="LLM_")
    
    provider: str = Field(default="anthropic", description="LLM provider (anthropic/openai)")
    model: str = Field(default="claude-3-5-sonnet-20241022", description="Model name")
    temperature: float = Field(default=0.7, description="Sampling temperature")
    max_tokens: int = Field(default=4096, description="Max tokens in response")
    api_key: Optional[str] = Field(default=None, description="API key (falls back to env var)")


# =============================================================================
# Memory Configuration
# =============================================================================

class MemoryConfig(BaseSettings):
    """Configuration for memory system."""
    
    model_config = SettingsConfigDict(env_prefix="MEMORY_")
    
    memory_dir: str = Field(default="./memory", description="Memory files directory")
    short_term_ttl: int = Field(default=3600, description="Short-term memory TTL in seconds")
    working_memory_auto_save: bool = Field(default=True, description="Auto-save working memory")
    daily_log_retention_days: int = Field(default=30, description="Daily log retention")


# =============================================================================
# RAG Configuration
# =============================================================================

class RAGConfig(BaseSettings):
    """Configuration for RAG (Retrieval Augmented Generation)."""
    
    model_config = SettingsConfigDict(env_prefix="RAG_")
    
    embedding_model: str = Field(
        default="text-embedding-3-small",
        description="Embedding model name"
    )
    chroma_persist_dir: str = Field(
        default="./data/vector_db",
        description="ChromaDB persistence directory"
    )
    index_batch_size: int = Field(default=100, description="Messages per batch")
    index_interval_minutes: int = Field(default=5, description="Indexing frequency")
    max_messages_per_channel: int = Field(default=200, description="Max messages to index")
    similarity_threshold: float = Field(default=0.7, description="Min similarity score")
    top_k_results: int = Field(default=10, description="Number of results to retrieve")


# =============================================================================
# Scheduler Configuration
# =============================================================================

class SchedulerConfig(BaseSettings):
    """Configuration for scheduler."""
    
    model_config = SettingsConfigDict(env_prefix="SCHEDULER_")
    
    heartbeat_interval_seconds: int = Field(default=60, description="Heartbeat frequency")
    max_concurrent_jobs: int = Field(default=10, description="Max parallel jobs")
    timezone: str = Field(default="UTC", description="Default timezone")
    job_store_url: Optional[str] = Field(default=None, description="Job store database URL")


# =============================================================================
# Main Settings
# =============================================================================

class Settings(BaseSettings):
    """
    Main application settings.
    
    This is the root configuration class that aggregates all sub-configurations.
    It can be loaded from a YAML file and/or environment variables.
    
    Usage:
        settings = get_settings()
        print(settings.agent.name)
        print(settings.llm.model)
    """
    
    # Sub-configurations
    agent: AgentConfig = Field(default_factory=AgentConfig)
    llm: LLMConfig = Field(default_factory=LLMConfig)
    memory: MemoryConfig = Field(default_factory=MemoryConfig)
    rag: RAGConfig = Field(default_factory=RAGConfig)
    scheduler: SchedulerConfig = Field(default_factory=SchedulerConfig)
    mcp_servers: MCPServersConfig = Field(default_factory=MCPServersConfig)
    
    # Global settings
    debug: bool = Field(default=False, description="Debug mode")
    log_level: str = Field(default="INFO", description="Logging level")
    
    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Validate log level is one of the allowed values."""
        allowed = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        v_upper = v.upper()
        if v_upper not in allowed:
            raise ValueError(f"log_level must be one of {allowed}")
        return v_upper


# =============================================================================
# Settings Loading
# =============================================================================

# Cache for settings singleton
_settings_cache: Optional[Settings] = None


def load_yaml_config(config_path: str) -> dict:
    """
    Load configuration from YAML file.
    
    Args:
        config_path: Path to YAML config file
        
    Returns:
        Dictionary with configuration values
    """
    path = Path(config_path)
    if not path.exists():
        return {}
    
    try:
        with open(path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    except Exception as e:
        print(f"Warning: Could not load config from {config_path}: {e}")
        return {}


def get_settings(
    config_path: str = "config/settings.yaml",
    env_path: str = "config/.env",
    verbose: bool = False,
) -> Settings:
    """
    Get application settings (singleton).
    
    This function loads settings from multiple sources in order:
    1. Default values defined in Pydantic models
    2. YAML config file
    3. Environment variables
    4. .env file
    
    Args:
        config_path: Path to YAML config file
        env_path: Path to .env file
        verbose: Whether to print debug info
        
    Returns:
        Settings instance
    """
    global _settings_cache
    
    if _settings_cache is not None:
        return _settings_cache
    
    # Load from .env file if it exists
    if Path(env_path).exists():
        from dotenv import load_dotenv
        load_dotenv(env_path)
        if verbose:
            print(f"Loaded environment from {env_path}")
    
    # Load from YAML config
    yaml_config = load_yaml_config(config_path)
    if verbose and yaml_config:
        print(f"Loaded config from {config_path}")
    
    # Create settings instance
    # Pydantic Settings will automatically pick up environment variables
    _settings_cache = Settings(**yaml_config)
    
    if verbose:
        print(f"Settings loaded: agent={_settings_cache.agent.name}, "
              f"llm={_settings_cache.llm.provider}")
    
    return _settings_cache


def reload_settings() -> Settings:
    """Force reload settings from disk."""
    global _settings_cache
    _settings_cache = None
    return get_settings()
