# Simple Agent

> Multi-Agent Collaboration System with Swarm Intelligence, Task Decomposition, and Intelligent Scheduling

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-Apache%202.0-green.svg)](LICENSE)

## Quick Start

New here? Start with the **[Quick Start Guide](docs/QUICKSTART.md)** -- get your first agent running in 5 minutes.

## Key Features

- **Strategy Router** -- 7 execution strategies (`direct`, `decompose`, `plan_reflect`, `tree_of_thought`, `swarm`, `swarm_voting`, `multi_path`) automatically selected based on task complexity and agent availability
- **Self-Healing System** -- Automatic recovery with circuit breaker, fallback strategies, memory compression, and agent switching
- **Iterative Improvement Loop** -- Multi-round optimization with independent quality evaluation and configurable quality thresholds
- **Swarm Orchestration** -- Builder-pattern orchestrator with parallel workflows, task dependency graphs, and shared blackboard
- **Three-Layer Memory** -- Short-term context, long-term persistence, and skill library with intelligent compression
- **Sandbox Isolation** -- Directory-based sandbox with input/process/output separation
- **Extension System** -- Runtime plugin system with lifecycle management
- **Nine-Layer System Prompt** -- Structured, composable prompt assembly
- **CLI + Server Architecture** -- Lightweight local CLI with remote FastAPI server and SSE streaming

## Installation

```bash
cd server
pip install -e .
```

## Usage

### CLI

```bash
# Single task
cd cli && python -m cli "Write a sorting function"

# Interactive mode
python -m cli

# With specific agent
python -m cli "Review this code" --agent reviewer
```

### Python API

```python
from simple_agent.core.factory import create_agent

agent = create_agent("developer")
result = agent.run("Write a function that merges two sorted lists")
print(result)
```

### Server

```bash
cd server && python main.py --port 8000
# API docs: http://localhost:8000/docs
```

## Documentation

| Document | Description |
|----------|-------------|
| [Quick Start](docs/QUICKSTART.md) | **Start here** -- installation, first agent, strategy routing, swarm demo |
| [Architecture](docs/ARCHITECTURE.md) | System design, layer architecture, core components |
| [User Guide](docs/03-USER-GUIDE.md) | Deep dive into Swarm usage and configuration |
| [Development](docs/04-DEVELOPMENT.md) | Build custom agents, tools, and extensions |
| [Advanced](docs/05-ADVANCED.md) | Self-healing, iterative improvement, and advanced patterns |
| [Changelog](CHANGELOG.md) | Version history and release notes |

## Built-in Agents

| Category | Agents |
|----------|--------|
| Development | developer, architect, reviewer, tester, deployer |
| Product | product_manager, documenter, planner |
| AI/ML | ai_researcher, ml_engineer, nlp_engineer, prompt_engineer |
| Data | data_analyst, data_engineer, quant_analyst |
| Finance | financial_analyst, trading_strategist, risk_manager |
| Security | security_agent, performance_agent |

## Running Tests

```bash
# Core tests (~30 seconds)
./tests/run_daily_tests.sh

# Full test suite
cd server && pytest tests/
```

## License

Apache 2.0 -- see [LICENSE](LICENSE)
