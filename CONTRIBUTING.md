# Contributing to Molbot

Thank you for your interest in contributing to Molbot! This document provides guidelines and instructions for contributing to this project.

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [Development Setup](#development-setup)
- [How to Contribute](#how-to-contribute)
- [Style Guidelines](#style-guidelines)
- [Commit Messages](#commit-messages)
- [Pull Request Process](#pull-request-process)
- [Development Workflow](#development-workflow)

## Code of Conduct

This project adheres to the [Contributor Covenant Code of Conduct](CODE_OF_CONDUCT.md). By participating, you are expected to uphold this code.

## Getting Started

### Prerequisites

- Python 3.11 or higher
- Git
- A GitHub account

### Fork the Repository

1. Fork the repository on GitHub
2. Clone your fork locally:
   ```bash
   git clone https://github.com/YOUR_USERNAME/whatsapp-ai-assistant.git
   cd whatsapp-ai-assistant
   ```
3. Add the upstream remote:
   ```bash
   git remote add upstream https://github.com/aniketparsewar/whatsapp-ai-assistant.git
   ```

## Development Setup

1. **Create a virtual environment:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   pip install -e ".[dev,test]"
   ```

3. **Install pre-commit hooks:**
   ```bash
   pre-commit install
   ```

4. **Copy environment file:**
   ```bash
   cp config/.env.example config/.env
   # Edit config/.env with your API keys for testing
   ```

5. **Verify setup:**
   ```bash
   pytest tests/ -v
   ```

## How to Contribute

### Reporting Bugs

Before creating a bug report, please:

1. Check the [existing issues](https://github.com/aniketparsewar/whatsapp-ai-assistant/issues) to avoid duplicates
2. Try the latest version to see if the bug is already fixed
3. Collect relevant information (OS, Python version, error messages)

When reporting a bug, use the [bug report template](.github/ISSUE_TEMPLATE/bug_report.md) and include:
- A clear description of the bug
- Steps to reproduce
- Expected vs actual behavior
- Environment details
- Relevant logs (with sensitive info removed)

### Suggesting Features

Feature suggestions are welcome! Please:

1. Check if the feature is already suggested or implemented
2. Use the [feature request template](.github/ISSUE_TEMPLATE/feature_request.md)
3. Clearly describe the use case and benefits
4. Provide examples if possible

### Contributing Code

1. **Find or create an issue:**
   - Comment on an existing issue to express interest
   - Or create a new issue describing what you want to work on

2. **Create a branch:**
   ```bash
   git checkout -b feature/your-feature-name
   # or
   git checkout -b fix/issue-description
   ```

3. **Make your changes:**
   - Write clean, documented code
   - Add tests for new functionality
   - Update documentation as needed

4. **Test your changes:**
   ```bash
   pytest tests/ -v
   ruff check src/ tests/
   mypy src/
   ```

5. **Commit your changes:**
   ```bash
   git add .
   git commit -m "feat: add your feature description"
   ```

6. **Push and create a PR:**
   ```bash
   git push origin feature/your-feature-name
   ```
   Then create a pull request on GitHub.

## Style Guidelines

### Python Code Style

We use the following tools to ensure code quality:

- **[Black](https://black.readthedocs.io/)**: Code formatting
  ```bash
  black src/ tests/
  ```

- **[Ruff](https://docs.astral.sh/ruff/)**: Linting
  ```bash
  ruff check src/ tests/
  ruff format src/ tests/
  ```

- **[MyPy](https://mypy.readthedocs.io/)**: Type checking
  ```bash
  mypy src/
  ```

### Code Guidelines

- Follow [PEP 8](https://pep8.org/) style guide
- Use type hints for function parameters and return values
- Write docstrings for all public functions and classes (Google style)
- Keep functions focused and small
- Add comments for complex logic
- Use meaningful variable names

### Example

```python
from typing import List, Optional

async def retrieve_messages(
    channel_id: str,
    limit: int = 50,
    since: Optional[datetime] = None,
) -> List[Message]:
    """
    Retrieve messages from a channel.
    
    Args:
        channel_id: The channel identifier
        limit: Maximum number of messages to retrieve
        since: Only retrieve messages after this timestamp
        
    Returns:
        List of Message objects
        
    Raises:
        ChannelNotFoundError: If the channel doesn't exist
    """
    # Implementation here
    pass
```

## Commit Messages

We follow [Conventional Commits](https://www.conventionalcommits.org/) for commit messages:

```
<type>(<scope>): <description>

[optional body]

[optional footer]
```

### Types

- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style changes (formatting, missing semi colons, etc)
- `refactor`: Code refactoring
- `perf`: Performance improvements
- `test`: Adding or updating tests
- `chore`: Build process or auxiliary tool changes

### Examples

```
feat(memory): add encryption for sensitive data

fix(agent): resolve intent classification for short messages

docs(readme): update installation instructions

test(rag): add tests for context retrieval

refactor(mcp): simplify WhatsApp server initialization
```

## Pull Request Process

1. **Before submitting:**
   - Ensure all tests pass
   - Run linting and type checking
   - Update relevant documentation
   - Add tests for new functionality
   - Rebase on latest main branch

2. **PR description should:**
   - Reference related issues (e.g., "Fixes #123")
   - Describe what changed and why
   - Include screenshots if UI changes
   - List any breaking changes

3. **Review process:**
   - Maintainers will review within a few days
   - Address any requested changes
   - Once approved, a maintainer will merge

4. **After merge:**
   - Your contribution will be acknowledged in release notes
   - Thank you for helping improve Molbot! 🎉

## Development Workflow

### Project Structure

```
src/
├── agent/          # Core agent logic
├── memory/         # Memory system
├── rag/            # RAG/Vector search
├── mcp_servers/    # MCP tool servers
├── scheduler/      # Task scheduling
└── utils/          # Utilities
```

### Adding a New MCP Server

See the [MCP Guide](docs/MCP_GUIDE.md) for detailed instructions.

Quick steps:
1. Create `src/mcp_servers/your_service/`
2. Implement `server.py` with FastMCP
3. Add configuration to `src/utils/config.py`
4. Register in `src/agent/agent.py`
5. Add tests in `tests/test_mcp_servers/`

### Testing

Write tests for all new functionality:

```python
# tests/test_your_module.py
import pytest

async def test_your_function():
    """Test description."""
    result = await your_function()
    assert result == expected
```

Run tests:
```bash
pytest tests/ -v              # Run all tests
pytest tests/test_memory.py   # Run specific test file
pytest tests/ -k "test_name"  # Run tests matching pattern
```

## Questions?

- Check the [documentation](docs/)
- Open a [discussion](https://github.com/aniketparsewar/whatsapp-ai-assistant/discussions)
- Join our community Discord (coming soon!)

## Recognition

Contributors will be:
- Listed in the README contributors section
- Mentioned in release notes
- Added to the hall of fame (coming soon!)

Thank you for contributing to Molbot! 🚀
