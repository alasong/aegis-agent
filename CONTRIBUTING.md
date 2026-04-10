# Contributing to aegis-agent

Thank you for your interest in contributing! This guide covers the essential steps for contributing code.

---

## Table of Contents

- [Development Environment Setup](#development-environment-setup)
- [Running Tests](#running-tests)
- [Submitting a Pull Request](#submitting-a-pull-request)
- [Code Style Guidelines](#code-style-guidelines)
- [Commit Message Conventions](#commit-message-conventions)
- [Architecture Overview](#architecture-overview)

---

## Development Environment Setup

### Prerequisites

- Python 3.9+
- pip (Python package manager)
- git

### Quick Start

```bash
# 1. Clone the repository
git clone https://github.com/your-org/aegis-agent.git
cd aegis-agent

# 2. Create a virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# 3. Install the package in development mode
cd server
pip install -e .

# Or install dependencies directly
pip install -r requirements.txt

# 4. Install test dependencies
pip install pytest

# 5. Verify setup by running tests
python3 -m pytest tests/test_deep_core.py -v
```

### Project Structure

```
aegis-agent/
├── server/
│   └── aegis_agent/
│       ├── core/              # Core layer (Agent, tools, memory, strategies)
│       ├── swarm/             # Swarm layer (orchestration, scheduling, workflows)
│       ├── tools/             # Tool implementations
│       ├── builtin_agents/    # Built-in specialized agents
│       ├── services/          # API, session, daemon services
│       ├── extensions/        # Extension system
│       ├── cli_commands/      # CLI command handlers
│       ├── dev/               # Development utilities
│       └── custom_agents/     # User-defined agents
├── tests/                     # Test suite
├── configs/                   # Configuration files
├── docs/                      # Documentation
└── examples/                  # Example code
```

---

## Running Tests

### Quick Test (Core Tests)

Run this after any change to `core/` or `swarm/`:

```bash
cd server
python3 -m pytest tests/test_deep_core.py tests/test_self_healing.py tests/test_self_healing_enhanced.py -v --tb=short
```

### Daily Core Tests

```bash
cd server
./tests/run_daily_tests.sh
```

### Full Test Suite

```bash
cd server
./tests/run_all_tests.sh
```

### Single Test File

```bash
cd server
python3 -m pytest tests/test_deep_core.py -v
```

### Single Test Function

```bash
cd server
python3 -m pytest tests/test_deep_core.py::TestClassName::test_method_name -v
```

---

## Submitting a Pull Request

### 1. Create a Branch

```bash
git checkout -b feat/your-feature-name   # for features
git checkout -b fix/issue-description    # for bug fixes
git checkout -b docs/update-readme       # for documentation
```

### 2. Make Changes

- Follow the [Code Style Guidelines](#code-style-guidelines)
- Keep changes minimal and focused
- Add tests for new functionality

### 3. Run Tests

```bash
cd server
python3 -m pytest tests/test_deep_core.py tests/test_self_healing.py -v --tb=short
```

### 4. Commit

```bash
git add path/to/changed/files
git commit -m "fix(core): resolve issue with agent memory serialization"
```

### 5. Push and Create PR

```bash
git push -u origin feat/your-feature-name
# Then create a PR via the GitHub UI
```

### PR Checklist

- [ ] Code follows [code style guidelines](#code-style-guidelines)
- [ ] Commit messages follow [conventions](#commit-message-conventions)
- [ ] Tests pass (`test_deep_core.py`, `test_self_healing.py`)
- [ ] New code includes tests
- [ ] No `TODO`, `FIXME`, `HACK`, or `console.log` / `print` debug statements left behind
- [ ] No new security issues (see [CLAUDE.md](CLAUDE.md) for security rules)

---

## Code Style Guidelines

### Python Style

- Follow [PEP 8](https://peps.python.org/pep-0008/) for Python code
- Use 4-space indentation (no tabs)
- Maximum line length: 120 characters
- Use type hints for function signatures
- Use `snake_case` for variables and functions, `PascalCase` for classes

### Imports

```python
# Standard library (alphabetical)
import json
import os
from typing import Optional, List, Dict

# Third party (alphabetical)
import requests
import yaml

# Local application (relative when possible)
from .memory import Memory
from .tool import BaseTool, ToolResult
```

### Error Handling

```python
# Use try/except with specific exceptions
try:
    result = self._execute_tool(name, args)
except TypeError as e:
    return ToolResult(success=False, output="", error=f"Invalid arguments: {e}")
except Exception as e:
    return ToolResult(success=False, output="", error=f"Execution failed: {e}")
```

### Docstrings

Use Google-style docstrings:

```python
def execute_task(self, task: str, verbose: bool = False) -> ExecutionResult:
    """Execute a task and return the result.

    Args:
        task: Task description string.
        verbose: Whether to print detailed execution info.

    Returns:
        ExecutionResult with success status and output.
    """
```

### Security Rules (Zero Tolerance)

- Never use `eval()` or `exec()` with user input
- Never use string concatenation for SQL queries
- Never hardcode API keys or passwords
- Always enforce sandbox directory boundaries
- Dangerous operations require `confirmed_by_user=True`

---

## Commit Message Conventions

Format: `type(scope): description`

### Types

| Type | Description | Example |
|------|-------------|---------|
| `feat` | New feature | `feat(swarm): add parallel workflow support` |
| `fix` | Bug fix | `fix(core): handle empty tool registry gracefully` |
| `docs` | Documentation | `docs(readme): add installation instructions` |
| `test` | Test changes | `test(core): add lifecycle tests for agent cloning` |
| `refactor` | Code refactoring | `refactor(core): extract strategy factory from router` |
| `chore` | Maintenance | `chore(deps): update fastapi to >=0.100.0` |
| `perf` | Performance | `perf(core): cache strategy router results` |

### Rules

- Subject line: max 72 characters, imperative mood
- Body (optional): explain **what** and **why**, not **how**
- Reference issues: `Closes #123` or `Refs: #456`

### Examples

```
fix(core): escape curly braces in f-string prompts

LLM prompts with f-strings were failing when the template
contained literal braces (e.g. JSON examples). This change
doubles all literal braces to escape them properly.

Closes #42
```

```
feat(swarm): add voting-based task consensus

New SwarmVotingTool allows multiple agents to vote on
task outcomes, providing consensus-based results for
ambiguous tasks.

Refs: #78
```

---

## Architecture Overview

### Core Layer (`aegis_agent/core/`)

The heart of the system. Contains:
- **Agent**: The primary agent class (`agent.py`)
- **EnhancedAgent**: Backward-compatible enhanced agent (`agent_enhanced.py`)
- **LayeredAgent**: Complexity-based routing agent (`layered_agent.py`)
- **Memory**: Message history management (`memory.py`)
- **LLM**: Language model abstraction (`llm.py`)
- **Tools**: Tool base class and registry (`tool.py`, `tool_registry.py`)
- **Strategies**: Execution strategies (`strategies.py`)

### Swarm Layer (`aegis_agent/swarm/`)

Multi-agent coordination:
- **Orchestrator**: Agent coordination (`orchestrator.py`)
- **Scheduler**: Task scheduling (`scheduler/scheduler.py`)
- **Workflow**: Sequential/parallel workflows

### Services Layer (`aegis_agent/services/`)

External-facing services:
- **API**: FastAPI server with authentication
- **Session**: Session management and persistence
- **WebSocket**: Real-time communication

---

## Additional Resources

- [CLAUDE.md](server/aegis_agent/core/CLAUDE.md) - Core layer development rules
- [CLAUDE.md](CLAUDE.md) - Global project configuration
- [ARCHITECTURE_GUIDE.md](docs/ARCHITECTURE_GUIDE.md) - Detailed architecture documentation
