"""
Pytest Configuration
====================

Shared fixtures and configuration for tests.
"""

import pytest
import asyncio


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for each test case."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
async def temp_memory_dir(tmp_path):
    """Provide a temporary directory for memory files."""
    return tmp_path / "memory"


@pytest.fixture
async def temp_vector_dir(tmp_path):
    """Provide a temporary directory for vector DB."""
    return tmp_path / "vector_db"
