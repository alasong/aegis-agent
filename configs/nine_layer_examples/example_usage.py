"""
Example usage of 9-Layer System Prompt Architecture
"""

from simple_agent.core.nine_layer_enhanced_agent import NineLayerEnhancedAgent
from simple_agent.core.strategy_router import StrategyRouter
from simple_agent.core.llm import OpenAILLM


def create_nine_layer_agent():
    """Create an agent with 9-layer system prompt architecture"""

    # Initialize LLM
    llm = OpenAILLM()

    # Create strategy router
    strategy_router = StrategyRouter()

    # Create 9-layer enhanced agent
    agent = NineLayerEnhancedAgent(
        llm=llm,
        workspace_dir=".",
        hooks_dir="./.openclaw/hooks",
        skills_dir="./skills",
        strategy_router=strategy_router,
    )

    return agent


def example_usage():
    """Example of using the 9-layer agent"""

    agent = create_nine_layer_agent()

    # Run a simple task
    result = agent.run("帮我分析这个项目的架构")
    print(f"Result: {result}")

    # Run a complex task
    result = agent.run("设计一个微服务架构，包括用户服务、订单服务和支付服务")
    print(f"Result: {result}")


if __name__ == "__main__":
    example_usage()
