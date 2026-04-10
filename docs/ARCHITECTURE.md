# Architecture Overview

Simple Agent is a multi-agent collaboration system with swarm intelligence, task decomposition, and intelligent scheduling.

## Layer Architecture

```
+------------------------------------------------------------------+
|                    Interface Layer                               |
|  CLI Client (requests)     |     FastAPI Server (uvicorn)        |
|  python -m cli             |     HTTP + SSE streaming            |
+------------------------------------------------------------------+
                              |
+------------------------------------------------------------------+
|                  Coordination Layer                              |
|  SwarmOrchestrator  |  TaskScheduler  |  TaskDecomposer          |
|  Blackboard         |  MessageBus     |  Collaboration Patterns  |
+------------------------------------------------------------------+
                              |
+------------------------------------------------------------------+
|                    Execution Layer                               |
|  Agent (lifecycle)  |  Strategy Router  |  Iterative Optimizer   |
|  Self-Healing       |  Memory System    |  Sandbox               |
+------------------------------------------------------------------+
                              |
+------------------------------------------------------------------+
|                  Infrastructure Layer                            |
|  LLM (OpenAI SDK)   |  Tools (bash/file/web) |  Extensions       |
+------------------------------------------------------------------+
```

## Core Components

### Agent

The fundamental execution unit. Each agent has:
- **LLM integration** via the OpenAI SDK-compatible abstraction layer
- **Tool execution** through a registry-based tool system
- **Memory management** with short-term, long-term, and skill-based memory
- **Self-healing** with automatic retry, agent switching, and task decomposition
- **Nine-layer system prompt** assembly for structured prompt construction

Agents are created via the factory pattern:
```python
agent = create_agent("developer")
result = agent.run("task description")
```

### Strategy Router

Automatic strategy selection based on task analysis:
1. **Estimate complexity** via keyword analysis
2. **Identify required skills** from the task description
3. **Check agent pool coverage**
4. **LLM-assisted refinement** for complex tasks
5. **Select strategy** from 7 options: `direct`, `decompose`, `plan_reflect`, `tree_of_thought`, `swarm`, `swarm_voting`, `multi_path`

### Memory System

Three-layer memory architecture:
- **Short-term**: Current conversation context with automatic overflow detection
- **Long-term**: Persistent storage for session history
- **Skill library**: Learned capabilities that persist across sessions

The memory system includes intelligent compression for tool outputs (search results, code) and conversation summarization when context approaches limits.

### Tools

Built-in tool categories:
- **File operations**: Read, write, and manage files with sandbox protection
- **Bash execution**: Shell commands with sandbox directory constraints
- **Web search**: Internet search via configurable providers
- **HTTP requests**: REST API calls
- **Reasoning tools**: Tree of Thought, Iterative Optimizer, Swarm Voting

## Swarm Layer

### Orchestrator

The `SwarmOrchestrator` coordinates multi-agent collaboration using a builder pattern:

```python
swarm = (SwarmOrchestratorBuilder()
    .with_agents(["developer", "tester", "documenter"])
    .with_max_concurrent(3)
    .build())
```

### Scheduler

Task scheduling with dependency awareness:
- **Topological sorting** for dependency resolution
- **Critical path analysis** for execution ordering
- **Parallel workflow** execution with configurable concurrency
- **Load balancing** across available agents

### Collaboration Patterns

Pre-built patterns for team coordination:
- **Pair Programming**: Developer + reviewer working together
- **Brainstorm**: Multi-agent idea generation and evaluation
- **Review Voting**: Democratic decision making
- **Hierarchical Approval**: Multi-level review chain

### Shared State

- **Blackboard**: Key-value store with publish/subscribe for inter-agent state sharing
- **Message Bus**: Event-driven communication between agents and components

## Extension System

Plug-in architecture for runtime extensibility:

| Component | Purpose |
|-----------|---------|
| `Extension` (base class) | Lifecycle management (PENDING, LOADED, ACTIVE, ERROR, UNLOADED) |
| `ExtensionConfig` | Versioning, dependencies, tags |
| `ExtensionLoader` | Dynamic loading and unloading |
| `ExtensionRegistry` | Discovery and registration |
| `ExtensionManager` | Runtime coordination |
| `@extension` decorator | Declarative registration |

Extensions can add new tools, agents, collaboration patterns, or modify existing behavior at runtime.

## CLI and Server

### CLI Client

Lightweight local client with minimal dependencies:
- Interactive mode for conversational usage
- Single-shot mode for one-off tasks
- Session management commands
- Debug tools for diagnostics

### FastAPI Server

REST API server with streaming support:
- **SSE streaming** for real-time output
- **Session management** with persistent and temporary sessions
- **Task tracking** with status query endpoints
- **Auto-generated docs** via Swagger UI at `/docs`

### Deployment Model

```
Local CLI (lightweight)     Remote Server (full)
  requests-only         -->     FastAPI + LLM + Swarm
  Interactive mode            Session store + output dir
  Debug commands              Agent pool + tool registry
```

## Built-in Agents

25+ specialized agents organized by category:

| Category | Agents |
|----------|--------|
| Development | developer, architect, reviewer, tester, deployer |
| Product | product_manager, documenter, planner |
| AI/ML | ai_researcher, ml_engineer, nlp_engineer, prompt_engineer |
| Data | data_analyst, data_engineer, quant_analyst |
| Finance | financial_analyst, trading_strategist, risk_manager |
| Security | security_agent, performance_agent |

## Package Structure

```
simple_agent/
  core/              Agent lifecycle, memory, LLM, sandbox, resilience
  swarm/             Orchestration, scheduling, collaboration
  tools/             Built-in tools (bash, file, web, HTTP, reasoning)
  services/          API service, session store, daemon, task scheduler
  builtin_agents/    25+ pre-configured agent definitions
  extensions/        Plugin system (base, loader, registry, manager)
  security/          Script security and fact checking
  dev/               Debug and development tools
  customization/     Custom agent and template system
```
