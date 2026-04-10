"""
Enhanced Agent with 9-Layer System Prompt Architecture
Integrates OpenClaw's 9-layer architecture with existing strategy routing

DEPRECATED: This module is preserved for backward compatibility.
New code should use the base Agent class with efficient_strategy or
EnhancedAgent for strategy-based execution.

The 9-layer system_prompt architecture provides advanced prompt engineering
but introduces tight coupling to the nine_layer/ subdirectory.

Recommended alternatives:
  - For strategy-based execution: use EnhancedAgent
  - For efficient execution: use Agent with EfficientPlanStrategy
  - For custom prompt architectures: extend Agent directly
"""

import warnings
import asyncio
from typing import Optional
from .agent import Agent
from .memory import Memory, Experience, EnhancedMemory
from .strategies import StrategyFactory
from .strategy_router import StrategyRouter
from .nine_layer.system_prompt import NineLayerSystemPrompt
from .nine_layer.inbound_context import ConversationContext


class NineLayerEnhancedAgent(Agent):
    """Enhanced Agent with 9-layer system prompt architecture"""

    def __init__(
        self,
        llm,
        tools=None,
        workspace_dir: Optional[str] = None,
        hooks_dir: Optional[str] = None,
        skills_dir: Optional[str] = None,
        memory: Optional[EnhancedMemory] = None,
        strategy_router: Optional[StrategyRouter] = None,
        **kwargs,
    ):
        warnings.warn(
            "NineLayerEnhancedAgent is deprecated. Use EnhancedAgent or Agent with "
            "EfficientPlanStrategy instead.",
            DeprecationWarning,
            stacklevel=2
        )
        self.nine_layer_system = NineLayerSystemPrompt(
            workspace_dir=workspace_dir, hooks_dir=hooks_dir, skills_dir=skills_dir
        )

        system_prompt = self.nine_layer_system.build_system_prompt()

        super().__init__(llm, tools, system_prompt, **kwargs)

        self.memory_enhanced = memory or EnhancedMemory()

        self.strategy_router = strategy_router

        if self.strategy_router and not self.strategy_router.agent_pool:
            self.strategy_router.agent_pool = [self]

        self.confidence_threshold = 0.7

    def run(
        self,
        user_input: str,
        verbose: bool = True,
        debug: bool = False,
        output_dir: Optional[str] = None,
        enable_self_healing: bool = True,
        enable_sandbox: bool = True,
    ) -> str:
        """Main execution flow with 9-layer system prompt integration"""
        conversation_context = ConversationContext(
            messages=list(self.memory.messages),
            current_turn=len(self.memory.messages),
            shared_files=[],
            clipboard_content=None,
            tool_results=[],
        )

        updated_system_prompt = self.nine_layer_system.build_system_prompt(
            conversation_context=conversation_context
        )

        if self.memory.messages and self.memory.messages[0].get("role") == "system":
            self.memory.messages[0]["content"] = updated_system_prompt
        else:
            self.memory.messages.insert(
                0, {"role": "system", "content": updated_system_prompt}
            )

        if self.strategy_router:
            result = asyncio.run(self.strategy_router.route(user_input))
            strategy_name = result.strategy.value
            if verbose:
                print(f"[Meta] StrategyRouter 选择策略：{strategy_name}")
        else:
            strategy_name = "direct"

        strategy = StrategyFactory.create(strategy_name)
        strategy_result = asyncio.run(strategy.execute(self, user_input, verbose))

        exp = Experience(
            content=user_input,
            context=str(strategy_result.suggested_agents)
            if hasattr(strategy_result, "suggested_agents")
            else "",
            result=strategy_result.output
            if hasattr(strategy_result, "output")
            else str(strategy_result),
            success=strategy_result.success
            if hasattr(strategy_result, "success")
            else True,
            tags=[strategy_name],
        )
        self.memory_enhanced.add_to_short_term(exp)

        if len(self.memory_enhanced.experiences) % 10 == 0:
            reflection = self.memory_enhanced.reflect()
            self.memory_enhanced.reflections.append(reflection)

        return (
            strategy_result.output
            if hasattr(strategy_result, "output")
            else str(strategy_result)
        )

    def update_active_model(self, model_id: str):
        """Update active model across all layers"""
        self.nine_layer_system.update_active_model(model_id)

    def update_environment(self, environment: str):
        """Update environment across all layers"""
        self.nine_layer_system.update_environment(environment)
