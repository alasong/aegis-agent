# Quick Start Guide

Get up and running with Simple Agent in under 5 minutes.

## Prerequisites

- Python 3.10 or higher
- pip (Python package manager)
- An LLM API key (OpenAI-compatible or any OpenAI SDK-compatible provider)

## Installation

### From Source (Recommended for Development)

```bash
git clone https://github.com/song/simple-agent.git
cd simple-agent/server
pip install -e .
```

### Development Dependencies

```bash
pip install -e ".[dev]"
```

## Configuration

Set your LLM API credentials. Simple Agent uses the OpenAI SDK, so it works with any OpenAI-compatible API provider.

### Option 1: Environment Variables

```bash
export OPENAI_API_KEY="your-api-key"
export OPENAI_BASE_URL="https://api.openai.com/v1"  # or your provider's URL
```

### Option 2: Configuration File

Create or edit your agent YAML config in `configs/agents/`:

```yaml
llm:
  api_key: "your-api-key"
  model: "gpt-4"
  base_url: "https://api.openai.com/v1"
```

## Your First Agent

Five lines to get started:

```python
from simple_agent.core.factory import create_agent

# Create a developer agent
agent = create_agent("developer")

# Run a task
result = agent.run("Write a Python function that merges two sorted lists")
print(result)
```

## Strategy Routing

Simple Agent automatically selects the best execution strategy based on task complexity. You can inspect the routing decision:

```python
from simple_agent.core.strategy_router import create_router
import asyncio

router = create_router()

async def route_task():
    result = await router.route("Build a REST API with authentication")
    print(f"Strategy: {result.strategy.value}")
    print(f"Reason: {result.reason}")
    print(f"Complexity: {result.complexity_estimate:.2f}")
    print(f"Suggested Agents: {result.suggested_agents}")

asyncio.run(route_task())
```

**Strategy Decision Matrix:**

| Complexity | Skills Needed | Agent Coverage | Strategy |
|------------|--------------|----------------|----------|
| Low (<=0.4) | Single | - | `direct` - Direct execution |
| Low (<=0.4) | Multiple | Good (>=80%) | `swarm` - Multi-agent collaboration |
| Medium (0.4-0.7) | Single | - | `plan_reflect` - Plan and reflect |
| Medium (0.4-0.7) | Multiple | Poor | `tree_of_thought` - Multi-path exploration |
| High (>0.7) | Multiple | Good (>=80%) | `swarm` - Full collaboration |
| High (>0.7) | Single | - | `tree_of_thought` - Deep exploration |

## Swarm Collaboration

Multi-agent collaboration for complex tasks:

```python
import asyncio
from simple_agent.swarm.orchestrator import SwarmOrchestratorBuilder

# Build orchestrator with builder pattern
swarm = (SwarmOrchestratorBuilder()
    .with_agents(["developer", "tester", "documenter"])
    .with_max_concurrent(3)
    .with_verbose(True)
    .build())

# Solve complex task
async def main():
    result = await swarm.solve("Build a user authentication system with tests and docs")
    print(f"Completed: {result.tasks_completed} tasks")
    print(f"Failed: {result.tasks_failed} tasks")
    print(f"Time: {result.execution_time:.1f}s")

asyncio.run(main())
```

### Parallel Workflow

Run independent tasks in parallel:

```python
from simple_agent.swarm import ParallelWorkflow

workflow = ParallelWorkflow(max_concurrent=3)
results = await workflow.execute([
    {"task": "Implement user model", "agent": "developer"},
    {"task": "Write API tests", "agent": "tester"},
    {"task": "Create API docs", "agent": "documenter"},
])
```

## Self-Healing in Action

Agents recover from errors automatically:

```python
from simple_agent.core.factory import create_agent

agent = create_agent("developer", enable_self_healing=True)

# If the LLM API fails, the self-healing system will:
# 1. Retry with backoff
# 2. Switch to a backup agent if retry fails
# 3. Decompose the task into smaller pieces if needed
# 4. Fall back to cached results if available

result = agent.run("Complex task that might hit rate limits")
```

## CLI Usage

Run tasks from the command line:

```bash
# Single task
cd cli
python -m cli "Write a sorting function"

# Interactive mode
python -m cli

# Specify agent
python -m cli "Review this code" --agent reviewer
```

## API Endpoints

Start the server:

```bash
cd server
python main.py --port 8000
```

Access the API:
- **Swagger UI**: http://localhost:8000/docs
- **Agent execution**: `POST /api/v1/agent/run`
- **Task status**: `GET /api/v1/task/{id}/status`
- **Session list**: `GET /api/v1/session/list`

## Architecture Overview

Simple Agent has a three-layer architecture:

```
CLI / API (Interface Layer)
    |
Swarm Orchestration (Coordination Layer)
    |
Agent Core (Execution Layer)
    |
Tools, Memory, LLM (Infrastructure Layer)
```

See [docs/ARCHITECTURE.md](./ARCHITECTURE.md) for details.

## Next Steps

- **[Architecture Guide](./ARCHITECTURE.md)** - Understand the system design and components
- **[User Guide](./03-USER-GUIDE.md)** - Deep dive into Swarm usage and configuration
- **[Development Guide](./04-DEVELOPMENT.md)** - Build custom agents and tools
- **[Advanced Features](./05-ADVANCED.md)** - Self-healing, iterative improvement, and extensions

## Running Tests

```bash
# Quick core tests (~30 seconds)
./tests/run_daily_tests.sh

# Full test suite
cd server && pytest tests/
```

## Troubleshooting

| Problem | Solution |
|---------|----------|
| API key not found | Set `OPENAI_API_KEY` environment variable |
| LLM connection fails | Check `OPENAI_BASE_URL` matches your provider |
| Agent returns empty result | Enable debug mode: `/debug on` in CLI |
| Sandbox permission error | Ensure task files are within `sandbox/` directory |
| Import error | Run `pip install -e .` from `server/` directory |
