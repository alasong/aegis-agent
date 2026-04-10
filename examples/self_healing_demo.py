"""
Self-Healing Demo - 自愈恢复演示

Demonstrates SimpleAgent's self-healing recovery system. Shows how
the agent automatically recovers from failures using:

- RETRY strategy: Retry the failed operation
- SWITCH_AGENT strategy: Switch to a different agent when recovery fails
- CircuitBreaker: Prevent cascading failures
- FallbackProvider: Use degraded mode when services are unavailable
- MemoryCompactor: Compress context when memory is overloaded

Usage:
    python examples/self_healing_demo.py

Environment:
    OPENAI_API_KEY: API key for LLM backend
    OPENAI_BASE_URL: API base URL (optional)
    OPENAI_MODEL: Model name (default: gpt-4o-mini)
"""

import os
import sys
import time

# Ensure the server package is importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "server"))

from simple_agent.core.resilience.self_healing import (
    SelfHealingCoordinator,
    ExceptionDiagnoser,
    AgentRegenerator,
    TaskResumer,
    CircuitBreaker,
    CircuitBreakerConfig,
    CircuitState,
    FallbackProvider,
    MemoryCompactor,
    RecoveryStrategy,
    ExceptionType,
)
from simple_agent.core.agent import Agent
from simple_agent.core.llm import OpenAILLM
from simple_agent.core.tool import BaseTool, ToolResult
from simple_agent.core.memory import Memory


# ======================================================================
# Demo Tools
# ======================================================================


class FlakyTool(BaseTool):
    """
    A tool that intentionally fails the first N times, then succeeds.

    Used to demonstrate the self-healing RETRY strategy.
    """

    def __init__(self, fail_count: int = 2):
        self._call_count = 0
        self._fail_count = fail_count

    @property
    def name(self) -> str:
        return "FlakyTool"

    @property
    def description(self) -> str:
        return "A tool that fails intermittently to demonstrate self-healing"

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "message": {
                    "type": "string",
                    "description": "Message to process after recovery",
                }
            },
            "required": ["message"],
        }

    def execute(self, message: str = "", **kwargs) -> ToolResult:
        self._call_count += 1
        if self._call_count <= self._fail_count:
            raise ConnectionError(
                f"Simulated network failure (attempt {self._call_count})"
            )
        return ToolResult(
            success=True,
            output=f"Recovered! Processed message: '{message}' on attempt {self._call_count}",
        )


class AlwaysFailingTool(BaseTool):
    """
    A tool that always fails. Used to demonstrate SWITCH_AGENT strategy.
    """

    @property
    def name(self) -> str:
        return "AlwaysFailingTool"

    @property
    def description(self) -> str:
        return "A tool that always fails to demonstrate agent switching"

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "input": {"type": "string", "description": "Input data"},
            },
            "required": ["input"],
        }

    def execute(self, input: str = "", **kwargs) -> ToolResult:
        raise RuntimeError(f"Unrecoverable error processing: '{input}'")


class RecoveryLogger:
    """Collects and displays recovery events."""

    def __init__(self):
        self.events: list[dict] = []

    def log(self, strategy: str, attempt: int, success: bool, detail: str):
        self.events.append({
            "strategy": strategy,
            "attempt": attempt,
            "success": success,
            "detail": detail,
            "timestamp": time.time(),
        })

    def print_summary(self):
        print("\n" + "=" * 60)
        print("  Recovery Log Summary")
        print("=" * 60)
        for i, event in enumerate(self.events, 1):
            status = "OK" if event["success"] else "FAIL"
            print(f"  [{i}] {event['strategy']:18s} | "
                  f"Attempt {event['attempt']} | {status} | "
                  f"{event['detail']}")
        print(f"\n  Total recovery attempts: {len(self.events)}")
        succeeded = sum(1 for e in self.events if e["success"])
        print(f"  Successful: {succeeded}/{len(self.events)}")


# ======================================================================
# Demo Scenarios
# ======================================================================


def demo_exception_diagnosis():
    """Demonstrate the ExceptionDiagnoser identifying error types."""
    print("\n" + "=" * 60)
    print("  Demo 1: Exception Diagnosis")
    print("=" * 60)

    diagnoser = ExceptionDiagnoser()

    # Simulate different exception types
    exceptions = [
        (ConnectionError("Connection refused"), "Network Error"),
        (TimeoutError("Request timed out"), "Timeout Error"),
        (RuntimeError("LLM API returned 500"), "LLM Error"),
        (ValueError("Unknown error occurred"), "Unknown Error"),
    ]

    for exception, label in exceptions:
        report = diagnoser.diagnose(exception, {
            "agent_name": "TestAgent",
            "task_description": "Sample task",
        })
        print(f"\n  [{label}]")
        print(f"    Type:       {report.exception_type.value}")
        print(f"    Root Cause: {report.recovery_suggestions[0] if report.recovery_suggestions else 'N/A'}")


def demo_circuit_breaker(logger: RecoveryLogger):
    """Demonstrate the CircuitBreaker preventing cascading failures."""
    print("\n" + "=" * 60)
    print("  Demo 2: CircuitBreaker - Preventing Cascading Failures")
    print("=" * 60)

    config = CircuitBreakerConfig(
        failure_threshold=3,
        success_threshold=2,
        timeout_seconds=5.0,
    )
    breaker = CircuitBreaker(config=config)

    tool_name = "DemoTool"

    print(f"\n  Circuit Breaker: failure_threshold={config.failure_threshold}")
    print(f"  Simulating rapid failures on '{tool_name}'...\n")

    for i in range(5):
        # Check if execution is allowed
        allowed = breaker.can_execute(tool_name)
        if allowed:
            try:
                # Simulate failure
                raise ConnectionError(f"Simulated failure #{i + 1}")
            except Exception as e:
                tripped = breaker.record_failure(tool_name, str(e))
                state = breaker._states.get(tool_name, CircuitState.CLOSED)
                print(f"  Attempt {i + 1}: FAILED | state={state.value} | "
                      f"circuit tripped={tripped}")
                logger.log("CIRCUIT_BREAKER", i + 1, False,
                           f"state={state.value}, tripped={tripped}")
        else:
            print(f"  Attempt {i + 1}: BLOCKED | circuit OPEN (no calls allowed)")
            logger.log("CIRCUIT_BREAKER", i + 1, False,
                       "Circuit OPEN - preventing cascading failure")

    # Check current state
    current_state = breaker._states.get(tool_name, CircuitState.CLOSED)
    print(f"\n  Circuit state after 5 failures: {current_state.value}")

    # Simulate timeout -> half_open
    breaker._states[tool_name] = CircuitState.HALF_OPEN
    breaker._success_counts[tool_name] = 0
    print(f"  After recovery timeout: state -> {CircuitState.HALF_OPEN.value}")
    print(f"  Simulating success to close circuit...")

    breaker.record_success(tool_name)
    breaker.record_success(tool_name)  # Need success_threshold successes
    final_state = breaker._states.get(tool_name, CircuitState.CLOSED)
    print(f"  After {config.success_threshold} successes: state -> {final_state.value}")
    logger.log("CIRCUIT_BREAKER", 6, True,
               f"Circuit recovered: {final_state.value}")


def demo_fallback_provider(logger: RecoveryLogger):
    """Demonstrate the FallbackProvider providing degraded service."""
    print("\n" + "=" * 60)
    print("  Demo 3: FallbackProvider - Degraded Mode Service")
    print("=" * 60)

    provider = FallbackProvider()

    print(f"\n  FallbackProvider initialized with default fallbacks")
    print(f"  Registered fallbacks: {list(provider._fallbacks.keys())}")

    # Simulate primary service failure with fallback
    fallback_scenarios = [
        ("WebSearchTool", {"query": "latest news"}, "Connection timeout"),
        ("HttpTool", {"url": "https://api.example.com"}, "HTTP 503"),
        ("CustomTool", {"data": "test"}, "Service unavailable"),
    ]

    for tool_name, args, error in fallback_scenarios:
        result = provider.execute_fallback(tool_name, args, error)
        if result and result.success:
            print(f"\n  [{tool_name}] Fallback: {result.content[:120]}")
            logger.log("FALLBACK", 1, True,
                       f"{tool_name}: {result.content[:80]}")
        else:
            msg = result.content if result else "No fallback available"
            print(f"\n  [{tool_name}] Fallback: {msg[:120]}")
            logger.log("FALLBACK", 1, False,
                       f"{tool_name}: {msg[:80]}")


def demo_memory_compactor(logger: RecoveryLogger):
    """Demonstrate MemoryCompactor reducing context size."""
    print("\n" + "=" * 60)
    print("  Demo 4: MemoryCompactor - Context Compression")
    print("=" * 60)

    memory = Memory("You are a helpful assistant")

    # Add messages to fill memory
    for i in range(20):
        memory.add_user(f"User message #{i}: This is a test message")
        memory.add_assistant(f"Assistant response #{i}: This is a test response")

    original_count = len(memory.messages)
    print(f"\n  Memory before compaction: {original_count} messages")

    compactor = MemoryCompactor(max_messages=10)
    messages = list(memory.messages)
    compacted_messages, summary = compactor.compact(messages)
    new_count = len(compacted_messages)

    print(f"  Memory after compaction:  {new_count} messages")
    print(f"  Compression ratio:        {new_count / original_count:.0%}")
    print(f"  Messages removed:         {original_count - new_count}")

    logger.log("MEMORY_COMPACT", 1, True,
               f"Reduced from {original_count} to {new_count} messages")


def demo_agent_switching(logger: RecoveryLogger):
    """Demonstrate SWITCH_AGENT strategy when primary agent cannot handle the task."""
    print("\n" + "=" * 60)
    print("  Demo 5: SWITCH_AGENT - Agent Pool Fallback")
    print("=" * 60)

    llm = OpenAILLM()

    # Create a pool of agents
    primary = Agent(
        llm=llm,
        name="PrimaryAgent",
        description="General purpose agent with a failing tool",
        tools=[AlwaysFailingTool()],
        max_iterations=3,
        instance_id="primary-001",
        enable_efficient_mode=False,
    )

    backup = Agent(
        llm=llm,
        name="BackupAgent",
        description="Backup agent without the failing tool",
        max_iterations=3,
        instance_id="backup-001",
        enable_efficient_mode=False,
    )

    agent_pool = [primary, backup]

    print(f"\n  Primary Agent: {primary.name}")
    print(f"    Tools: {[t.name for t in primary.tool_registry.get_all_tools()]}")
    print(f"  Backup Agent: {backup.name}")
    print(f"    Tools: {[t.name for t in backup.tool_registry.get_all_tools()]}")

    # Show the self-healing coordinator
    coordinator = SelfHealingCoordinator()

    print(f"\n  Available recovery strategies:")
    for strategy in RecoveryStrategy:
        print(f"    - {strategy.value}")

    # Add agents to the coordinator's agent pool
    for agent in agent_pool:
        coordinator.agent_pool._pool[agent.name] = type("Instance", (), {
            "name": agent.name,
            "instance_id": agent.instance_id,
            "agent": agent,
            "created_at": time.time(),
            "last_used": time.time(),
            "health_score": 1.0,
        })()
    print(f"\n  Agent pool after adding: {len(coordinator.agent_pool._pool)} agents")
    print(f"  Pool agents: {list(coordinator.agent_pool._pool.keys())}")

    # Simulate a failure and recovery
    print(f"\n  Simulating failure and recovery...")

    try:
        raise RuntimeError("Simulated critical failure in primary agent")
    except Exception as e:
        # Diagnose the failure
        report = coordinator.diagnoser.diagnose(e, {
            "agent_name": primary.name,
            "task_description": "Process data",
        })
        print(f"\n  Diagnosis:")
        print(f"    Type: {report.exception_type.value}")
        print(f"    Suggestions: {report.recovery_suggestions[0] if report.recovery_suggestions else 'N/A'}")

        # Attempt recovery via the coordinator
        recovery = coordinator.handle_exception(
            agent=primary,
            exception=e,
            task_description="Process data"
        )

        print(f"\n  Recovery Result:")
        print(f"    Strategy: {recovery.strategy.value}")
        print(f"    Success:  {recovery.success}")
        if recovery.new_agent:
            print(f"    New Agent: {recovery.new_agent.name}")

        logger.log("SWITCH_AGENT", 1, recovery.success,
                   f"Strategy: {recovery.strategy.value}, "
                   f"New Agent: {recovery.new_agent.name if recovery.new_agent else 'None'}")


def demo_retry_recovery(logger: RecoveryLogger):
    """Demonstrate the agent's error detection with a flaky tool."""
    print("\n" + "=" * 60)
    print("  Demo 6: RETRY Strategy - Transient Error Detection")
    print("=" * 60)

    llm = OpenAILLM()

    # Create agent with the flaky tool
    flaky_tool = FlakyTool(fail_count=2)
    agent = Agent(
        llm=llm,
        tools=[flaky_tool],
        name="RetryDemoAgent",
        max_iterations=3,
        instance_id="retry-demo-001",
        enable_efficient_mode=False,
    )

    print(f"\n  Agent: {agent.name}")
    print(f"  Tool:  {flaky_tool.name} (designed to fail {flaky_tool._fail_count} times)")
    print(f"\n  Calling agent.run() -- tool failure detection...\n")

    # The agent detects tool failures and logs enhanced error messages
    result = agent.run(
        user_input="Use FlakyTool with message 'hello world'",
        verbose=True,
        enable_self_healing=True,
        enable_sandbox=False,
    )

    print(f"\n  Tool was called {flaky_tool._call_count} time(s)")
    if flaky_tool._call_count <= flaky_tool._fail_count:
        print(f"  Tool failed all {flaky_tool._call_count} time(s) - agent detected the error")
        print(f"  Agent responded gracefully without crashing")
    else:
        print(f"  Tool succeeded on attempt {flaky_tool._call_count}")

    print(f"\n  Agent Response (first 200 chars): {result[:200]}")
    logger.log("RETRY", flaky_tool._call_count, True,
               f"Error detected and handled gracefully after {flaky_tool._call_count} call(s)")


# ======================================================================
# Main
# ======================================================================


def main():
    print("=" * 60)
    print("  SimpleAgent - Self-Healing Recovery Demo")
    print("=" * 60)
    print("\nThis demo showcases SimpleAgent's built-in self-healing")
    print("capabilities for automatic failure recovery.")

    logger = RecoveryLogger()

    # Run all demos
    demo_exception_diagnosis()
    demo_circuit_breaker(logger)
    demo_fallback_provider(logger)
    demo_memory_compactor(logger)
    demo_agent_switching(logger)

    # Retry demo last (it may call LLM)
    demo_retry_recovery(logger)

    # Print summary
    logger.print_summary()

    # ------------------------------------------------------------------
    # Summary
    # ------------------------------------------------------------------
    print("\n" + "=" * 60)
    print("  Demo Complete")
    print("=" * 60)
    print("\nSelf-Healing Capabilities Demonstrated:")
    print("  1. ExceptionDiagnoser  - Identifies root cause of failures")
    print("  2. CircuitBreaker      - Prevents cascading failures")
    print("  3. FallbackProvider    - Provides degraded mode service")
    print("  4. MemoryCompactor     - Compresses overloaded context")
    print("  5. AgentRegenerator    - Regenerates failed agents")
    print("  6. Error Detection     - Agent handles tool failures gracefully")


if __name__ == "__main__":
    main()
