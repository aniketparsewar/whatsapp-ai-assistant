"""
Helper Utilities
================

Common helper functions used throughout the application.
"""

import json
import re
from datetime import datetime, timezone
from typing import Any, Optional, TypeVar, Union

T = TypeVar("T")


def safe_json_loads(data: Union[str, bytes], default: Optional[T] = None) -> Union[dict, list, T]:
    """
    Safely parse JSON data with fallback.
    
    Args:
        data: JSON string or bytes
        default: Default value to return on parse error
        
    Returns:
        Parsed JSON or default value
        
    Example:
        result = safe_json_loads('{"key": "value"}', default={})
        result = safe_json_loads('invalid json', default={})  # Returns {}
    """
    try:
        return json.loads(data)
    except (json.JSONDecodeError, TypeError):
        return default if default is not None else {}


def truncate_text(text: str, max_length: int, suffix: str = "...") -> str:
    """
    Truncate text to maximum length.
    
    Args:
        text: Text to truncate
        max_length: Maximum length
        suffix: Suffix to add when truncated
        
    Returns:
        Truncated text
        
    Example:
        truncate_text("Hello World", 8)  # Returns "Hello..."
    """
    if len(text) <= max_length:
        return text
    return text[: max_length - len(suffix)] + suffix


def format_timestamp(
    dt: Optional[datetime] = None,
    format_str: str = "%Y-%m-%d %H:%M:%S",
    tz: timezone = timezone.utc,
) -> str:
    """
    Format a timestamp for display.
    
    Args:
        dt: Datetime object (defaults to now)
        format_str: strftime format string
        tz: Timezone to use
        
    Returns:
        Formatted timestamp string
    """
    if dt is None:
        dt = datetime.now(tz)
    elif dt.tzinfo is None:
        dt = dt.replace(tzinfo=tz)
    return dt.strftime(format_str)


def parse_timestamp(
    timestamp_str: str,
    format_str: str = "%Y-%m-%d %H:%M:%S",
) -> Optional[datetime]:
    """
    Parse a timestamp string to datetime.
    
    Args:
        timestamp_str: Timestamp string
        format_str: Expected format
        
    Returns:
        Datetime object or None if parsing fails
    """
    try:
        return datetime.strptime(timestamp_str, format_str)
    except ValueError:
        return None


def sanitize_filename(filename: str) -> str:
    """
    Sanitize a string for use as a filename.
    
    Removes or replaces characters that are invalid in filenames.
    
    Args:
        filename: Original filename
        
    Returns:
        Sanitized filename
    """
    # Replace invalid characters with underscore
    sanitized = re.sub(r'[<>:"/\\|?*]', "_", filename)
    # Remove leading/trailing spaces and dots
    sanitized = sanitized.strip(" .")
    # Limit length
    return truncate_text(sanitized, 200)


def chunk_list(items: list, chunk_size: int) -> list[list]:
    """
    Split a list into chunks of specified size.
    
    Args:
        items: List to chunk
        chunk_size: Size of each chunk
        
    Returns:
        List of chunks
        
    Example:
        chunk_list([1, 2, 3, 4, 5], 2)  # Returns [[1, 2], [3, 4], [5]]
    """
    return [items[i : i + chunk_size] for i in range(0, len(items), chunk_size)]


def merge_dicts(base: dict, override: dict) -> dict:
    """
    Deep merge two dictionaries.
    
    Args:
        base: Base dictionary
        override: Dictionary with override values
        
    Returns:
        Merged dictionary
    """
    result = base.copy()
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = merge_dicts(result[key], value)
        else:
            result[key] = value
    return result


def get_nested_value(data: dict, path: str, default: Any = None) -> Any:
    """
    Get a nested value from a dictionary using dot notation.
    
    Args:
        data: Dictionary to search
        path: Dot-separated path (e.g., "user.profile.name")
        default: Default value if path not found
        
    Returns:
        Value at path or default
        
    Example:
        data = {"user": {"profile": {"name": "Alice"}}}
        get_nested_value(data, "user.profile.name")  # Returns "Alice"
    """
    keys = path.split(".")
    current = data
    for key in keys:
        if isinstance(current, dict) and key in current:
            current = current[key]
        else:
            return default
    return current


def set_nested_value(data: dict, path: str, value: Any) -> None:
    """
    Set a nested value in a dictionary using dot notation.
    
    Args:
        data: Dictionary to modify
        path: Dot-separated path
        value: Value to set
        
    Example:
        data = {}
        set_nested_value(data, "user.profile.name", "Alice")
        # data is now {"user": {"profile": {"name": "Alice"}}}
    """
    keys = path.split(".")
    current = data
    for key in keys[:-1]:
        if key not in current:
            current[key] = {}
        current = current[key]
    current[keys[-1]] = value


def count_tokens(text: str, model: str = "claude-3-sonnet") -> int:
    """
    Estimate token count for text.
    
    This is a rough estimate. For accurate counts, use tiktoken or API.
    
    Args:
        text: Text to count
        model: Model name (affects tokenization)
        
    Returns:
        Estimated token count
    """
    # Rough estimate: ~4 characters per token for English
    return len(text) // 4


def clean_whatsapp_message(text: str) -> str:
    """
    Clean up WhatsApp message text.
    
    Removes formatting characters, normalizes whitespace, etc.
    
    Args:
        text: Raw message text
        
    Returns:
        Cleaned text
    """
    # Normalize whitespace
    text = " ".join(text.split())
    # Remove zero-width characters
    text = re.sub(r'[\u200B-\u200D\uFEFF]', '', text)
    return text.strip()


def is_url(text: str) -> bool:
    """Check if text is a URL."""
    url_pattern = re.compile(
        r'^https?://'  # http:// or https://
        r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'  # domain
        r'localhost|'  # localhost
        r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # or IP
        r'(?::\d+)?'  # optional port
        r'(?:/?|[/?]\S+)$', re.IGNORECASE)
    return bool(url_pattern.match(text))


def extract_mentions(text: str) -> list[str]:
    """
    Extract @mentions from text.
    
    Args:
        text: Text to search
        
    Returns:
        List of mentioned usernames (without @)
    """
    mentions = re.findall(r'@(\w+)', text)
    return mentions


def mask_sensitive_data(text: str, visible_chars: int = 4) -> str:
    """
    Mask sensitive data like API keys.
    
    Args:
        text: Text to mask
        visible_chars: Number of characters to show at start and end
        
    Returns:
        Masked text
        
    Example:
        mask_sensitive_data("sk-abc123xyz", 4)  # Returns "sk-a*******xyz"
    """
    if len(text) <= visible_chars * 2:
        return "*" * len(text)
    return text[:visible_chars] + "*" * (len(text) - visible_chars * 2) + text[-visible_chars:]
