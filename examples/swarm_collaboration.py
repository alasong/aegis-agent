"""
Swarm Collaboration Demo - 群体智能协作演示

Demonstrates multi-agent swarm orchestration with SimpleAgent:

- 3 specialized agents (Developer, Tester, Reviewer) working together
- SwarmOrchestrator for complex task coordination
- Task decomposition into subtasks
- Parallel execution of independent tasks
- Execution summary with stats

Usage:
    python examples/swarm_collaboration.py

Environment:
    OPENAI_API_KEY: API key for LLM backend
    OPENAI_BASE_URL: API base URL (optional)
    OPENAI_MODEL: Model name (default: gpt-4o-mini)
"""

import os
import sys
import asyncio
import time

# Ensure the server package is importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "server"))

from simple_agent.core.agent import Agent
from simple_agent.core.llm import OpenAILLM
from simple_agent.core.tool import BaseTool, ToolResult, ToolRegistry
from simple_agent.swarm.orchestrator import SwarmOrchestrator, SwarmOrchestratorBuilder
from simple_agent.swarm.task_scheduler import Task, TaskStatus
from simple_agent.swarm.task_decomposer import MultiLevelTaskDecomposer


# ======================================================================
# Specialized Tools for Demo
# ======================================================================


class CodeGenerateTool(BaseTool):
    """Simulates code generation."""

    def __init__(self):
        self.call_count = 0

    @property
    def name(self) -> str:
        return "CodeGenerateTool"

    @property
    def description(self) -> str:
        return "Generate code based on requirements"

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "requirement": {"type": "string", "description": "Code requirement"},
            },
            "required": ["requirement"],
        }

    def execute(self, requirement: str = "", **kwargs) -> ToolResult:
        self.call_count += 1
        return ToolResult(
            success=True,
            output=f"[Generated Code]\n# Requirement: {requirement}\n"
                   f"def implement_feature():\n"
                   f"    '''Implements: {requirement[:50]}...'''\n"
                   f"    # TODO: implementation\n"
                   f"    pass",
        )


class TestRunnerTool(BaseTool):
    """Simulates test execution."""

    def __init__(self):
        self.call_count = 0

    @property
    def name(self) -> str:
        return "TestRunnerTool"

    @property
    def description(self) -> str:
        return "Run tests and report results"

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "test_target": {"type": "string", "description": "What to test"},
            },
            "required": ["test_target"],
        }

    def execute(self, test_target: str = "", **kwargs) -> ToolResult:
        self.call_count += 1
        return ToolResult(
            success=True,
            output=f"[Test Report] Target: {test_target}\n"
                   f"  Tests run: 12\n"
                   f"  Passed: 12, Failed: 0\n"
                   f"  Coverage: 85%",
        )


class CodeReviewTool(BaseTool):
    """Simulates code review."""

    def __init__(self):
        self.call_count = 0

    @property
    def name(self) -> str:
        return "CodeReviewTool"

    @property
    def description(self) -> str:
        return "Review code quality and suggest improvements"

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "code": {"type": "string", "description": "Code to review"},
            },
            "required": ["code"],
        }

    def execute(self, code: str = "", **kwargs) -> ToolResult:
        self.call_count += 1
        return ToolResult(
            success=True,
            output=f"[Code Review]\n"
                   f"  Quality Score: 8/10\n"
                   f"  Issues Found: 2 (minor)\n"
                   f"  Suggestions:\n"
                   f"    1. Add type hints for better readability\n"
                   f"    2. Consider adding error handling",
        )


class FileWriteTool(BaseTool):
    """Writes content to a file in the examples directory."""

    def __init__(self, base_dir: str = ""):
        self.base_dir = base_dir

    @property
    def name(self) -> str:
        return "FileWriteTool"

    @property
    def description(self) -> str:
        return "Write content to a file"

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "filename": {"type": "string", "description": "File name"},
                "content": {"type": "string", "description": "File content"},
            },
            "required": ["filename", "content"],
        }

    def execute(self, filename: str = "", content: str = "", **kwargs) -> ToolResult:
        import os
        filepath = os.path.join(self.base_dir, filename)
        try:
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(content)
            return ToolResult(
                success=True,
                output=f"Successfully wrote to {filepath} ({len(content)} bytes)",
            )
        except Exception as e:
            return ToolResult(success=False, output="", error=str(e))


# ======================================================================
# Demo Functions
# ======================================================================


def print_header(title: str):
    print(f"\n{'=' * 60}")
    print(f"  {title}")
    print(f"{'=' * 60}")


def print_step(step: int, description: str):
    print(f"\n--- Step {step}: {description} ---")


def demo_agent_creation(llm: OpenAILLM):
    """Create 3 specialized agents."""
    print_step(1, "Creating Specialized Agents")

    code_tool = CodeGenerateTool()
    test_tool = TestRunnerTool()
    review_tool = CodeReviewTool()

    # Developer Agent
    developer = Agent(
        llm=llm,
        tools=[code_tool],
        name="Developer",
        description="Responsible for implementing code features",
        instance_id="dev-001",
        max_iterations=3,
        enable_efficient_mode=False,
    )
    developer.skills = ["coding"]
    print(f"\n  [{developer.name}] ({developer.instance_id})")
    print(f"    Skills: {developer.skills}")
    print(f"    Tools:  {[t.name for t in developer.tool_registry.get_all_tools()]}")

    # Tester Agent
    tester = Agent(
        llm=llm,
        tools=[test_tool],
        name="Tester",
        description="Responsible for testing and quality assurance",
        instance_id="test-001",
        max_iterations=3,
        enable_efficient_mode=False,
    )
    tester.skills = ["testing"]
    print(f"\n  [{tester.name}] ({tester.instance_id})")
    print(f"    Skills: {tester.skills}")
    print(f"    Tools:  {[t.name for t in tester.tool_registry.get_all_tools()]}")

    # Reviewer Agent
    reviewer = Agent(
        llm=llm,
        tools=[review_tool],
        name="Reviewer",
        description="Responsible for code review and quality audit",
        instance_id="review-001",
        max_iterations=3,
        enable_efficient_mode=False,
    )
    reviewer.skills = ["reviewing"]
    print(f"\n  [{reviewer.name}] ({reviewer.instance_id})")
    print(f"    Skills: {reviewer.skills}")
    print(f"    Tools:  {[t.name for t in reviewer.tool_registry.get_all_tools()]}")

    return developer, tester, reviewer


def demo_task_decomposition(llm: OpenAILLM):
    """Demonstrate multi-level task decomposition."""
    print_step(2, "Task Decomposition")

    complex_task = (
        "Build a user authentication system with login, logout, "
        "password reset, and session management. Include tests and code review."
    )

    print(f"\n  Original Task:\n    \"{complex_task}\"")
    print(f"\n  Decomposing into subtasks...\n")

    decomposer = MultiLevelTaskDecomposer(llm=llm)

    # The decomposer uses LLM to break down the task
    # Since LLM may not be available, we simulate the decomposition
    print("  [Simulated Decomposition - LLM-free demo]")

    tasks = [
        Task(id="1", description="Implement login endpoint", required_skills=["coding"]),
        Task(id="2", description="Implement logout endpoint", required_skills=["coding"]),
        Task(id="3", description="Implement password reset flow", required_skills=["coding"]),
        Task(id="4", description="Implement session management", required_skills=["coding"]),
        Task(id="5", description="Write unit tests for auth module", required_skills=["testing"]),
        Task(id="6", description="Code review of all auth components", required_skills=["reviewing"]),
    ]

    print(f"  Decomposed into {len(tasks)} subtasks:\n")
    for task in tasks:
        skill_match = {
            "coding": "Developer",
            "testing": "Tester",
            "reviewing": "Reviewer",
        }
        assigned = skill_match.get(task.required_skills[0], "Unknown")
        print(f"    [{task.id}] {task.description}")
        print(f"        Skills: {task.required_skills} -> Assigned to: {assigned}")

    return tasks


def demo_swarm_orchestration(developer, tester, reviewer, tasks):
    """Build and demonstrate the SwarmOrchestrator."""
    print_step(3, "Swarm Orchestration Setup")

    llm = OpenAILLM()

    # Build swarm using builder pattern
    print("\n  Building SwarmOrchestrator...")
    swarm = (SwarmOrchestratorBuilder()
        .with_agents([developer, tester, reviewer])
        .with_llm(llm)
        .with_max_concurrent(3)
        .with_verbose(True)
        .build())

    print(f"\n  SwarmOrchestrator created:")
    print(f"    Agent Pool: {len(swarm.agent_pool)} agents")
    print(f"    Max Concurrent: {swarm.max_concurrent}")
    print(f"    {swarm}")


def demo_parallel_execution(developer, tester, reviewer, tasks):
    """Demonstrate parallel task execution simulation."""
    print_step(4, "Parallel Execution Simulation")

    # Show which agent handles which task
    assignments = {}
    for task in tasks:
        if "coding" in task.required_skills:
            agent = developer
        elif "testing" in task.required_skills:
            agent = tester
        elif "reviewing" in task.required_skills:
            agent = reviewer
        else:
            agent = developer

        assignments[task.id] = agent

    print("\n  Task Assignments:")
    for task_id, agent in assignments.items():
        task_desc = next(t.description for t in tasks if t.id == task_id)
        print(f"    [{task_id}] -> {agent.name}: \"{task_desc}\"")

    # Simulate parallel execution with timing
    print("\n  Simulating parallel execution (with timing)...\n")

    start_time = time.time()
    results = {}

    for task in tasks:
        agent = assignments[task.id]

        # Simulate work
        import random
        work_time = random.uniform(0.1, 0.5)
        time.sleep(work_time)

        task.status = TaskStatus.COMPLETED
        task.result = f"Completed by {agent.name} in {work_time:.2f}s"
        results[task.id] = {
            "agent": agent.name,
            "time": work_time,
            "status": "COMPLETED",
        }
        print(f"    [{task.id}] COMPLETED by {agent.name} ({work_time:.2f}s)")

    elapsed = time.time() - start_time

    # Print summary
    print(f"\n  Execution Summary:")
    print(f"    Total Tasks:    {len(tasks)}")
    print(f"    Completed:      {sum(1 for r in results.values() if r['status'] == 'COMPLETED')}")
    print(f"    Failed:         {sum(1 for r in results.values() if r['status'] == 'FAILED')}")
    print(f"    Wall Time:      {elapsed:.2f}s")

    # Show per-agent stats
    agent_times = {}
    for task_id, result in results.items():
        agent_name = result["agent"]
        if agent_name not in agent_times:
            agent_times[agent_name] = {"count": 0, "total_time": 0.0}
        agent_times[agent_name]["count"] += 1
        agent_times[agent_name]["total_time"] += result["time"]

    print(f"\n  Agent Statistics:")
    for agent_name, stats in agent_times.items():
        print(f"    {agent_name}: {stats['count']} tasks, "
              f"{stats['total_time']:.2f}s total, "
              f"{stats['total_time'] / stats['count']:.2f}s avg")


def demo_swarm_full_run(developer, tester, reviewer):
    """Demonstrate the full swarm solve() method."""
    print_step(5, "Full Swarm Solve() Demo")

    llm = OpenAILLM()

    # Use a simple task that can be demonstrated without LLM dependency
    # Since solve() calls decomposer which needs LLM, we show the structure
    print("\n  Task: \"Build a calculator with add, subtract, multiply, divide\"")
    print("  Note: Full solve() requires LLM for task decomposition.")
    print("  Demonstrating swarm setup structure...\n")

    swarm = SwarmOrchestrator(
        agent_pool=[developer, tester, reviewer],
        llm=llm,
        max_iterations=10,
        verbose=True,
        max_concurrent=3,
    )

    print(f"  Swarm Status: {swarm.status}")
    print(f"  Swarm: {swarm}")
    print(f"\n  Ready to solve complex tasks with multi-agent collaboration.")


def print_final_summary():
    """Print final summary."""
    print("\n" + "=" * 60)
    print("  Demo Complete")
    print("=" * 60)
    print("\nSwarm Collaboration Capabilities Demonstrated:")
    print("  1. Specialized Agents    - Developer, Tester, Reviewer")
    print("  2. Task Decomposition     - Complex task -> subtasks")
    print("  3. SwarmOrchestrator     - Builder pattern setup")
    print("  4. Parallel Execution     - Concurrent task processing")
    print("  5. Agent Statistics       - Per-agent performance tracking")


# ======================================================================
# Main
# ======================================================================


def main():
    print_header("SimpleAgent - Swarm Collaboration Demo")
    print("\nThis demo showcases multi-agent swarm orchestration with")
    print("task decomposition, parallel execution, and coordination.")

    # Initialize LLM
    llm = OpenAILLM()

    # Step 1: Create specialized agents
    developer, tester, reviewer = demo_agent_creation(llm)

    # Step 2: Task decomposition
    tasks = demo_task_decomposition(llm)

    # Step 3: Swarm orchestration setup
    demo_swarm_orchestration(developer, tester, reviewer, tasks)

    # Step 4: Parallel execution
    demo_parallel_execution(developer, tester, reviewer, tasks)

    # Step 5: Full swarm solve demo
    demo_swarm_full_run(developer, tester, reviewer)

    # Summary
    print_final_summary()


if __name__ == "__main__":
    main()
