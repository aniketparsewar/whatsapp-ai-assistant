"""
Logging Configuration
=====================

This module provides structured logging for the application.
It uses structlog for structured logging and rich for beautiful console output.

Features:
- Structured JSON logging for production
- Pretty console output for development
- Contextual logging (add context to all log messages)
- Log level configuration
"""

import asyncio
import logging
import sys
from typing import Any

import structlog
from rich.console import Console
from rich.logging import RichHandler


# =============================================================================
# Console for Rich output
# =============================================================================

console = Console()


# =============================================================================
# Logger Configuration
# =============================================================================

def configure_logging(
    log_level: str = "INFO",
    verbose: bool = False,
    json_format: bool = False,
) -> None:
    """
    Configure logging for the application.
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        verbose: Enable verbose output
        json_format: Use JSON format (for production), otherwise rich console
    """
    if verbose:
        log_level = "DEBUG"
    
    # Configure structlog
    structlog.configure(
        processors=[
            # Add timestamp
            structlog.processors.TimeStamper(fmt="iso"),
            # Add log level
            structlog.stdlib.add_log_level,
            # Add logger name
            structlog.stdlib.add_logger_name,
            # Format positional arguments
            structlog.stdlib.PositionalArgumentsFormatter(),
            # Add stack info on exception
            structlog.processors.StackInfoRenderer(),
            # Format exception info
            structlog.processors.format_exc_info,
            # Unicode decoder
            structlog.processors.UnicodeDecoder(),
            # Render based on format
            structlog.dev.ConsoleRenderer() if not json_format else structlog.processors.JSONRenderer(),
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )
    
    # Configure standard library logging
    handlers: list[logging.Handler] = []
    
    if json_format:
        # JSON format for production
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(
            structlog.stdlib.ProcessorFormatter(
                processor=structlog.processors.JSONRenderer(),
                foreign_pre_chain=[
                    structlog.processors.TimeStamper(fmt="iso"),
                    structlog.stdlib.add_log_level,
                ],
            )
        )
        handlers.append(handler)
    else:
        # Rich console format for development
        rich_handler = RichHandler(
            console=console,
            show_time=True,
            show_path=verbose,
            rich_tracebacks=True,
            tracebacks_show_locals=verbose,
        )
        rich_handler.setFormatter(
            logging.Formatter("%(message)s", datefmt="[%X]")
        )
        handlers.append(rich_handler)
    
    # Configure root logger
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        handlers=handlers,
        force=True,
    )
    
    # Reduce noise from third-party libraries
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("chromadb").setLevel(logging.WARNING)


def get_logger(name: str, **context: Any) -> structlog.stdlib.BoundLogger:
    """
    Get a structured logger with optional context.
    
    Args:
        name: Logger name (typically __name__)
        **context: Additional context to include in all log messages
        
    Returns:
        BoundLogger instance
        
    Example:
        logger = get_logger(__name__, component="agent")
        logger.info("Agent started", action="initialize")
        # Output: {"event": "Agent started", "component": "agent", "action": "initialize"}
    """
    logger = structlog.get_logger(name)
    if context:
        logger = logger.bind(**context)
    return logger


# =============================================================================
# Context Management
# =============================================================================

class LogContext:
    """
    Context manager for temporary log context.
    
    This is useful when you want to add context to a block of code
    without affecting the global logger.
    
    Example:
        with LogContext(request_id="123", user="alice"):
            logger.info("Processing request")
            # Logs will include request_id and user
    """
    
    def __init__(self, **context: Any):
        self.context = context
        self.token = None
    
    def __enter__(self) -> "LogContext":
        structlog.contextvars.bind_contextvars(**self.context)
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        for key in self.context:
            structlog.contextvars.unbind_contextvars(key)


def bind_context(**context: Any) -> None:
    """Bind context variables to the current context."""
    structlog.contextvars.bind_contextvars(**context)


def clear_context() -> None:
    """Clear all context variables."""
    structlog.contextvars.clear_contextvars()


# =============================================================================
# Utility Functions
# =============================================================================

def log_execution_time(logger: structlog.stdlib.BoundLogger, operation: str):
    """
    Decorator to log execution time of a function.
    
    Example:
        @log_execution_time(logger, "database_query")
        async def fetch_data():
            ...
    """
    import functools
    import time
    
    def decorator(func):
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            start = time.time()
            try:
                result = await func(*args, **kwargs)
                duration = time.time() - start
                logger.debug(
                    f"{operation} completed",
                    duration_ms=round(duration * 1000, 2),
                )
                return result
            except Exception as e:
                duration = time.time() - start
                logger.error(
                    f"{operation} failed",
                    duration_ms=round(duration * 1000, 2),
                    error=str(e),
                )
                raise
        
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            start = time.time()
            try:
                result = func(*args, **kwargs)
                duration = time.time() - start
                logger.debug(
                    f"{operation} completed",
                    duration_ms=round(duration * 1000, 2),
                )
                return result
            except Exception as e:
                duration = time.time() - start
                logger.error(
                    f"{operation} failed",
                    duration_ms=round(duration * 1000, 2),
                    error=str(e),
                )
                raise
        
        return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper
    
    return decorator
