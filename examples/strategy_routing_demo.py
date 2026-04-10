"""
Strategy Routing Demo - 策略路由演示

Demonstrates how SimpleAgent automatically routes tasks to different
execution strategies based on task complexity analysis.

The StrategyRouter evaluates:
- Task complexity (keyword-based scoring)
- Required professional skills (keyword matching)
- Agent pool coverage

And selects the optimal strategy:
- DIRECT: Simple tasks, single agent
- PLAN_REFLECT: Medium complexity, single skill
- TREE_OF_THOUGHT: High complexity, multi-skill exploration
- SWARM: Complex tasks requiring multiple specialized agents
- DECOMPOSE: Multi-skill tasks with insufficient agent coverage

Usage:
    python examples/strategy_routing_demo.py

Environment:
    OPENAI_API_KEY: API key for LLM backend
    OPENAI_BASE_URL: API base URL (optional)
    OPENAI_MODEL: Model name (default: gpt-4o-mini)
"""

import os
import sys
import asyncio

# Ensure the server package is importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "server"))

from simple_agent.core.strategy_router import (
    StrategyRouter,
    Strategy,
    ProfessionalAnalyzer,
    ComplexityEstimator,
)
from simple_agent.core.agent import Agent
from simple_agent.core.llm import OpenAILLM


def analyze_task(task: str, label: str, router: StrategyRouter):
    """Analyze and print the routing decision for a single task."""
    print(f"\n{'=' * 60}")
    print(f"Task: {label}")
    print(f"Input: \"{task}\"")
    print(f"{'=' * 60}")

    # Step 1: Show complexity estimation
    complexity = router.complexity_estimator.estimate(task)
    print(f"\n[1] Complexity Estimation: {complexity:.2f}")

    # Step 2: Show professional skill analysis
    skills = router.professional_analyzer.extract_skills(task)
    print(f"[2] Required Skills: {', '.join(skills) if skills else 'None detected'}")

    # Step 3: Show agent pool coverage
    coverage = router._check_agent_coverage(skills)
    if skills:
        print(f"[3] Agent Pool Coverage: {coverage['coverage_rate']:.0%} "
              f"({coverage['total_covered']}/{coverage['total_required']} skills covered)")
    else:
        print(f"[3] Agent Pool Coverage: N/A (no specific skills required)")

    # Step 4: Show routing decision
    result = router._determine_strategy(complexity, skills, coverage)
    print(f"\n[4] Routing Decision:")
    print(f"    Strategy:   {result.strategy.value.upper()}")
    print(f"    Reason:     {result.reason}")
    print(f"    Confidence: {result.confidence:.0%}")
    if result.suggested_agents:
        print(f"    Suggested:  {', '.join(result.suggested_agents)}")
    else:
        print(f"    Suggested:  None (single agent sufficient)")

    return result


def main():
    print("=" * 60)
    print("  SimpleAgent - Strategy Routing Demo")
    print("=" * 60)
    print("\nThis demo shows how the same task input gets routed to")
    print("different strategies based on complexity and skill analysis.\n")

    # ------------------------------------------------------------------
    # Step 1: Create an Agent pool with different "skills"
    # ------------------------------------------------------------------
    print("-" * 60)
    print("Step 1: Creating Agent Pool")
    print("-" * 60)

    llm = OpenAILLM()

    # Developer agent
    developer = Agent(
        llm=llm,
        name="Developer",
        description="Code development and implementation",
        instance_id="dev-001",
    )
    developer.skills = ["coding", "debugging"]

    # Tester agent
    tester = Agent(
        llm=llm,
        name="Tester",
        description="Software testing and quality assurance",
        instance_id="test-001",
    )
    tester.skills = ["testing"]

    # Reviewer agent
    reviewer = Agent(
        llm=llm,
        name="Reviewer",
        description="Code review and quality audit",
        instance_id="review-001",
    )
    reviewer.skills = ["reviewing"]

    # Architect agent
    architect = Agent(
        llm=llm,
        name="Architect",
        description="System architecture and design",
        instance_id="arch-001",
    )
    architect.skills = ["architect", "planning"]

    agent_pool = [developer, tester, reviewer, architect]
    print(f"Created {len(agent_pool)} agents: "
          f"{', '.join(a.name for a in agent_pool)}")

    # ------------------------------------------------------------------
    # Step 2: Create StrategyRouter
    # ------------------------------------------------------------------
    print("\n" + "-" * 60)
    print("Step 2: Creating StrategyRouter")
    print("-" * 60)

    router = StrategyRouter(agent_pool=agent_pool, llm=llm)
    print(f"Thresholds: low_max={router.complexity_thresholds['low_max']}, "
          f"medium_max={router.complexity_thresholds['medium_max']}, "
          f"swarm_min={router.complexity_thresholds['swarm_min']}")

    # ------------------------------------------------------------------
    # Step 3: Route tasks of different complexity levels
    # ------------------------------------------------------------------
    print("\n" + "-" * 60)
    print("Step 3: Routing Tasks of Different Complexity")
    print("-" * 60)

    # Task 1: Simple - should route to DIRECT
    analyze_task(
        task="你好",
        label="Simple Greeting",
        router=router,
    )

    # Task 2: Simple coding - should route to DIRECT (single skill, low complexity)
    analyze_task(
        task="写一个函数",
        label="Simple Coding Task",
        router=router,
    )

    # Task 3: Medium complexity - should route to PLAN_REFLECT
    analyze_task(
        task="开发一个完整的用户管理系统，包含认证和授权方案",
        label="Medium Complexity - API Development",
        router=router,
    )

    # Task 4: Multi-skill medium - should route to SWARM (multiple skills, good coverage)
    analyze_task(
        task="编写代码、写测试、并进行代码审查",
        label="Multi-Skill - Develop + Test + Review",
        router=router,
    )

    # Task 5: High complexity, multi-skill - should route to SWARM
    analyze_task(
        task="设计一个完整的微服务系统架构，包含多个并行服务、协作流程和全面测试方案",
        label="High Complexity - System Architecture",
        router=router,
    )

    # Task 6: High complexity, single skill - should route to TREE_OF_THOUGHT
    analyze_task(
        task="设计一个复杂的多条件并行数据处理算法",
        label="High Complexity - Algorithm Design",
        router=router,
    )

    # ------------------------------------------------------------------
    # Step 4: Show strategy mapping to tools
    # ------------------------------------------------------------------
    print("\n" + "-" * 60)
    print("Step 4: Strategy-to-Tool Mapping")
    print("-" * 60)

    for strategy in Strategy:
        tool_name = router.get_strategy_for_tool(
            type("Result", (), {"strategy": strategy})()
        )
        print(f"  {strategy.value:20s} -> {tool_name}")

    # ------------------------------------------------------------------
    # Summary
    # ------------------------------------------------------------------
    print("\n" + "=" * 60)
    print("  Demo Complete")
    print("=" * 60)
    print("\nKey Takeaways:")
    print("  - The StrategyRouter analyzes complexity and skills")
    print("  - Agent pool coverage influences the routing decision")
    print("  - Simple tasks use DIRECT for fast execution")
    print("  - Medium tasks use PLAN_REFLECT for iterative improvement")
    print("  - Complex multi-skill tasks use SWARM for collaboration")
    print("  - Complex single-skill tasks use TREE_OF_THOUGHT")


if __name__ == "__main__":
    main()
