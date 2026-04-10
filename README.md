# Aegis Agent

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

## Why AegisAgent?

When your agents fail, other frameworks crash. AegisAgent auto-recovers.

### vs. Other Frameworks

| Feature | AegisAgent | AutoGen | CrewAI | LangGraph |
|---------|:---:|:---:|:---:|:---:|
| Auto Strategy Routing | ✓ | ✗ | ✗ | ✗ |
| Self-Healing System | ✓ 6 strategies + circuit breaker | ✗ | ✗ | ✗ |
| Iterative Improvement Loop | ✓ | ✗ | ✗ | ✗ |
| Sandbox Isolation | ✓ | Docker only | ✗ | ✗ |
| 3-Layer Memory | ✓ | ✗ | Basic | ✗ |
| Reflection Learning | ✓ | ✗ | ✗ | ✗ |
| Efficient Mode (2 LLM calls) | ✓ | ✗ | ✗ | ✗ |
| CLI + Server | ✓ | Limited | ✗ | ✗ |
| Hot-Pluggable Extensions | ✓ | Plugins | Tools | ✗ |

### What Makes Us Different

- **自愈优先** — 唯一内置自愈系统的 Agent 框架。当任务失败时，自动恢复而不是崩溃
- **策略路由** — 7 种执行策略自动选择，零配置
- **高效模式** — LLM 调用从 5-10 次压缩到 2 次，直接降低 60%+ 成本
- **迭代改进** — 替代传统 self-reflection，评估→改进→执行闭环直到达标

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
from aegis_agent.core.factory import create_agent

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
| [Contributing](CONTRIBUTING.md) | How to contribute, coding standards, and PR workflow |
| [Examples](examples/) | Runnable demos: self-healing, strategy routing, swarm collaboration |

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

## Roadmap

| Priority | Feature | Status |
|----------|---------|--------|
| P0 | Anthropic Claude backend support | ✅ Done |
| P0 | GitHub Actions CI/CD | ✅ Done |
| P1 | Example projects (3 demos) | ✅ Done |
| P1 | Quick Start documentation | ✅ Done |
| P2 | Project rename (AegisAgent → TBD) | 📋 Evaluating |
| P2 | Agent variant consolidation | ✅ Done (deprecated variants marked) |
| P2 | Expert module decoupling | ✅ Done (optional imports) |
| P3 | Visual workflow editor | 📋 Planned |
| P3 | Human-in-the-loop approval workflow | 📋 Planned |
| P3 | LangChain/LlamaIndex integration | 📋 Planned |

> **Note on project name**: "AegisAgent" is the current name but under evaluation for a rename. The name was chosen for simplicity but undersells the comprehensive capabilities of the project. "AegisAgent" (Aegis = shield/protection in Greek mythology, conveying self-healing and resilience) is the leading candidate. The rename will touch package directories, setup.py, imports, and CLI -- it will be done in a dedicated release.

## Contributing

Contributions are welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) for our coding standards, PR workflow, and test requirements.

To get started quickly:

1. Read the [Quick Start Guide](docs/QUICKSTART.md) to understand the project structure
2. Explore the [examples/](examples/) directory for runnable demos:
   - `examples/self_healing_demo.py` -- Self-healing with circuit breaker
   - `examples/strategy_routing_demo.py` -- Automatic strategy selection
   - `examples/swarm_collaboration.py` -- Multi-agent swarm collaboration
3. Fork, create a branch, and submit a PR

## License

Apache 2.0 -- see [LICENSE](LICENSE)
