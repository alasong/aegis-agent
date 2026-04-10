# Changelog

All notable changes to Simple Agent will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-04-09

### Added

#### Strategy Router (7 Strategies)
- Unified decision system that automatically selects the optimal execution strategy based on task characteristics
- Seven strategies: `direct`, `decompose`, `plan_reflect`, `tree_of_thought`, `swarm`, `swarm_voting`, `multi_path`
- Complexity estimation via keyword analysis with LLM-assisted secondary confirmation
- Professional skill extraction from task descriptions (coding, testing, reviewing, analysis, etc.)
- Agent pool coverage analysis with coverage rate calculation
- Decision matrix based on complexity, professional needs, and agent coverage

#### Self-Healing System
- Six recovery strategies: `RETRY`, `REGENERATE_AGENT`, `SWITCH_AGENT`, `DECOMPOSE_TASK`, `SKIP_STEP`, `ABORT`
- Circuit breaker with three states (CLOSED, OPEN, HALF_OPEN) and configurable thresholds
- Graceful fallback system with strategies: `SKIP_WITH_NOTICE`, `LOCAL_KNOWLEDGE`, `CACHED_RESULT`
- Memory compression to handle context overflow (compresses conversation history while preserving key information)
- Agent pool for rapid backup agent switching
- Incremental checkpoint support for progress preservation

#### Iterative Improvement Loop
- Multi-round iterative optimizer with independent quality evaluation
- Configurable quality threshold for auto-stop (reached threshold stops iteration)
- Initial solution generation, feedback extraction, and solution optimization pipeline
- Score normalization supporting both raw (1-5) and normalized (0-1) scoring
- Full iteration history with timing metrics

#### Swarm Orchestration
- Builder pattern for declarative orchestrator construction (`SwarmOrchestratorBuilder`)
- Parallel workflow execution with configurable concurrency limits
- Task dependency graph with topological sorting and critical path analysis
- Blackboard for shared state management with publish/subscribe support
- Message bus for inter-agent communication
- Collaboration patterns: Pair Programming, Brainstorm, Review Voting, Hierarchical Approval
- Dynamic scaling and load balancing for agent pools

#### Three-Layer Memory System
- Short-term memory for current task context
- Long-term memory with persistent storage
- Skill library for learning and reusing capabilities
- Intelligent compression for tool outputs (search results, code outputs)
- Automatic context overflow detection and compression trigger

#### Sandbox Isolation
- Directory-based sandbox with input (read-only), process (read-write), and output directories
- Path validation preventing access outside sandbox boundaries
- Automatic temporary file and cache cleanup
- Task metadata manifest for each sandbox session

#### Extension System
- Base extension class with lifecycle management (PENDING, LOADED, ACTIVE, ERROR, UNLOADED)
- Extension configuration with versioning, dependencies, and tags
- Dynamic extension loading and unloading at runtime
- Extension registry and manager for discovery and coordination
- Decorator-based extension registration

#### Nine-Layer System Prompt Assembly
- Structured system prompt construction from nine composable layers
- Inbound conversation context management
- Model alias system for cross-provider compatibility
- Dynamic environment and model updates at runtime
- Skills registry integration

#### CLI + Server Architecture
- Lightweight CLI client with minimal dependencies (requests only)
- Remote server deployment with FastAPI + SSE streaming
- Session management with persistent and temporary session types
- Agent listing, task submission, and status query endpoints
- Auto-generated Swagger API documentation at `/docs`

### Changed
- Migrated `session.py`, `task_decomposer.py`, `task_queue.py`, `task_coordinator.py` to appropriate domain directories (swarm/services)
- Moved security modules (`script_security.py`, `fact_checker.py`) to dedicated `security/` directory
- Relocated development tools (`debug.py`, `flow_tracer.py`) to `dev/` directory

### Fixed
- **Strategy Router**: Robust JSON extraction from LLM responses with markdown code fence stripping and brace-delimited fallback
- **F-string Escaping**: Fixed curly brace escaping in f-string prompts that caused formatting errors
- **Memory Messages Property**: Added backward-compatible `messages` property for `EnhancedMemory` class
- **Context History**: Included conversation history in `EfficientPlanStrategy` LLM calls for proper multi-turn context
- **Iterative Improvement Loop**: Replaced broken self-reflection mechanism with working iterative improvement loop
- **Memory Compression**: Enhanced compression logic to preserve system messages and recent context while summarizing older messages

### Infrastructure
- Python 3.10+ support with Apache 2.0 license
- FastAPI backend with uvicorn server
- 25+ built-in agents across development, product, AI/ML, data, finance, and security categories
- Comprehensive test suite covering core, swarm, self-healing, tools, and integration scenarios
- Configuration-driven agent setup via YAML files
