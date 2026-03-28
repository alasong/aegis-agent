"""
Tests for Efficient Execution - 高效执行测试

测试：
1. IntentRouter - 意图分类器
2. EfficientPlanStrategy - 高效规划策略
3. Agent 集成 - 高效模式启用/禁用
"""

import pytest
import asyncio
from unittest.mock import Mock, patch, MagicMock
from dataclasses import dataclass


class TestIntentRouter:
    """测试意图路由器"""

    def test_intent_router_importable(self):
        """测试 IntentRouter 可导入"""
        from simple_agent.core.intent_router import IntentRouter, IntentResult

        assert IntentRouter is not None
        assert IntentResult is not None

    def test_intent_result_dataclass(self):
        """测试 IntentResult 数据类"""
        from simple_agent.core.intent_router import IntentResult

        result = IntentResult(
            type="simple",
            confidence=0.9,
            suggested_tools=[]
        )

        assert result.type == "simple"
        assert result.confidence == 0.9
        assert result.suggested_tools == []

    def test_classify_simple_greeting(self):
        """测试简单问候分类"""
        from simple_agent.core.intent_router import IntentRouter

        router = IntentRouter()

        # 问候语应分类为 simple
        result = router.classify("你好")
        assert result.type == "simple"

        result = router.classify("hello")
        assert result.type == "simple"

    def test_classify_simple_query(self):
        """测试简单查询分类"""
        from simple_agent.core.intent_router import IntentRouter

        router = IntentRouter()

        # 简单问题应分类为 simple
        result = router.classify("什么是 AI?")
        assert result.type == "simple"

        result = router.classify("how to do this")
        assert result.type == "simple"

    def test_classify_tool_call_web_search(self):
        """测试工具调用意图 - 网络搜索"""
        from simple_agent.core.intent_router import IntentRouter

        router = IntentRouter()

        # 包含搜索关键词应分类为 tool_call
        result = router.classify("帮我搜索最新的 AI 新闻")
        assert result.type == "tool_call"
        assert "WebSearchTool" in result.suggested_tools

        result = router.classify("search for Python docs")
        assert result.type == "tool_call"
        assert "WebSearchTool" in result.suggested_tools

    def test_classify_tool_call_bash(self):
        """测试工具调用意图 - Bash 执行"""
        from simple_agent.core.intent_router import IntentRouter

        router = IntentRouter()

        # 包含执行关键词应分类为 tool_call
        result = router.classify("运行这个命令")
        assert result.type == "tool_call"
        assert "BashTool" in result.suggested_tools

    def test_classify_tool_call_file_ops(self):
        """测试工具调用意图 - 文件操作"""
        from simple_agent.core.intent_router import IntentRouter

        router = IntentRouter()

        # 包含文件操作关键词
        result = router.classify("读取这个文件的内容")
        assert result.type == "tool_call"
        assert "ReadFileTool" in result.suggested_tools

        result = router.classify("保存结果到文件")
        assert result.type == "tool_call"
        assert "WriteFileTool" in result.suggested_tools

    def test_classify_complex_task(self):
        """测试复杂任务分类"""
        from simple_agent.core.intent_router import IntentRouter

        router = IntentRouter()

        # 长文本、复杂任务应分类为 complex
        # 注意：不要包含工具触发词如"帮我"或"执行"
        result = router.classify("""
        请分析这个项目的架构：
        1. 识别主要模块和依赖关系
        2. 评估代码质量和可维护性
        3. 提出重构建议
        4. 设计改进方案
        """)
        # 复杂任务检测基于长度和复杂关键词
        assert result.type in ["complex", "tool_call"]

    def test_classify_empty_input(self):
        """测试空输入"""
        from simple_agent.core.intent_router import IntentRouter

        router = IntentRouter()

        result = router.classify("")
        assert result.type in ["simple", "complex"]

    def test_router_has_keyword_patterns(self):
        """测试路由器有关键词模式"""
        from simple_agent.core.intent_router import IntentRouter

        router = IntentRouter()

        assert hasattr(router, '_simple_patterns')
        assert hasattr(router, '_tool_keywords')


class TestEfficientPlanStrategy:
    """测试高效规划策略"""

    def test_strategy_importable(self):
        """测试 EfficientPlanStrategy 可导入"""
        from simple_agent.core.efficient_strategy import EfficientPlanStrategy

        assert EfficientPlanStrategy is not None

    def test_strategy_is_execution_strategy(self):
        """测试策略继承自 ExecutionStrategy"""
        from simple_agent.core.efficient_strategy import EfficientPlanStrategy
        from simple_agent.core.strategies import ExecutionStrategy

        assert issubclass(EfficientPlanStrategy, ExecutionStrategy)

    def test_strategy_has_plan_method(self):
        """测试策略有规划方法"""
        from simple_agent.core.efficient_strategy import EfficientPlanStrategy

        strategy = EfficientPlanStrategy()

        assert hasattr(strategy, '_plan_tools')
        assert hasattr(strategy, '_synthesize')
        assert hasattr(strategy, '_format_tools')
        assert hasattr(strategy, '_format_results')

    def test_strategy_format_tools(self):
        """测试工具格式化"""
        from simple_agent.core.efficient_strategy import EfficientPlanStrategy
        from simple_agent.core.tool_registry import ToolRegistry
        from simple_agent.core.tool import BaseTool

        class MockTool(BaseTool):
            @property
            def name(self):
                return "MockTool"

            @property
            def description(self):
                return "A mock tool for testing"

            @property
            def parameters(self):
                return {"type": "object", "properties": {}}

            def execute(self, **kwargs):
                return Mock(success=True, output="done")

            def get_openai_tool_schema(self):
                return {"type": "function", "function": {"name": "MockTool"}}

        strategy = EfficientPlanStrategy()
        registry = ToolRegistry()
        registry.register(MockTool())

        formatted = strategy._format_tools(registry)

        assert "MockTool" in formatted
        assert "A mock tool for testing" in formatted

    def test_strategy_format_results(self):
        """测试结果格式化"""
        from simple_agent.core.efficient_strategy import EfficientPlanStrategy
        from simple_agent.core.tool import ToolResult

        strategy = EfficientPlanStrategy()

        results = [
            ({"name": "WebSearchTool", "id": "1"}, ToolResult(success=True, output="搜索结果")),
            ({"name": "BashTool", "id": "2"}, ToolResult(success=False, output="", error="执行失败")),
        ]

        formatted = strategy._format_results(results)

        assert "WebSearchTool" in formatted
        assert "成功" in formatted
        assert "BashTool" in formatted
        assert "失败" in formatted

    @pytest.mark.asyncio
    async def test_strategy_execute_no_tools(self):
        """测试无需工具时的执行"""
        from simple_agent.core.efficient_strategy import EfficientPlanStrategy
        from simple_agent.core.agent import Agent
        from unittest.mock import AsyncMock

        strategy = EfficientPlanStrategy()

        # Mock Agent
        agent = Mock()
        agent.tool_registry = Mock()
        agent.tool_registry.get_all_tools = Mock(return_value=[])

        # Mock _call_llm_async 方法（策略使用此方法）
        agent._call_llm_async = AsyncMock(return_value={
            "content": '{"needs_tools": false, "direct_response": "直接回答"}',
            "tool_calls": []
        })

        result = await strategy.execute(agent, "什么是 Python?")

        assert result.success
        assert result.tool_calls == 0
        # 无工具时应该只调用 1 次 LLM（规划）
        assert agent._call_llm_async.call_count == 1

    @pytest.mark.asyncio
    async def test_strategy_execute_with_tools(self):
        """测试有工具时的执行"""
        from simple_agent.core.efficient_strategy import EfficientPlanStrategy
        from simple_agent.core.agent import Agent
        from simple_agent.core.tool import BaseTool, ToolResult
        from unittest.mock import AsyncMock

        class MockTool(BaseTool):
            @property
            def name(self):
                return "MockTool"

            @property
            def description(self):
                return "Mock tool"

            @property
            def parameters(self):
                return {"type": "object", "properties": {}}

            def execute(self, **kwargs):
                return ToolResult(success=True, output="done")

            def get_openai_tool_schema(self):
                return {"type": "function", "function": {"name": "MockTool"}}

        strategy = EfficientPlanStrategy()

        # Mock Agent
        agent = Mock()
        agent.tool_registry = Mock()
        agent.tool_registry.get_all_tools = Mock(return_value=[MockTool()])
        agent._execute_tools_parallel = Mock(return_value=[
            ({"name": "MockTool", "id": "1", "arguments": {}}, ToolResult(success=True, output="结果"))
        ])

        # Mock _call_llm_async 方法（策略使用此方法）
        agent._call_llm_async = AsyncMock(side_effect=[
            # 第一次调用：规划
            {"content": '{"needs_tools": true, "tool_calls": [{"name": "MockTool", "arguments": {}}]}', "tool_calls": []},
            # 第二次调用：综合
            {"content": "综合回复", "tool_calls": []}
        ])

        result = await strategy.execute(agent, "帮我搜索")

        assert result.success
        assert result.tool_calls == 1
        # 有工具时应该调用 2 次 LLM（规划 + 综合）
        assert agent._call_llm_async.call_count == 2


class TestAgentEfficientMode:
    """测试 Agent 高效模式集成"""

    def test_agent_has_efficient_mode_param(self):
        """测试 Agent 有高效模式参数"""
        from simple_agent.core.agent import Agent

        # 检查 Agent.__init__ 接受 enable_efficient_mode
        import inspect
        sig = inspect.signature(Agent.__init__)
        params = list(sig.parameters.keys())

        assert 'enable_efficient_mode' in params

    def test_agent_efficient_mode_default_true(self):
        """测试高效模式默认启用"""
        from simple_agent.core.agent import Agent

        agent = Agent()

        assert agent.enable_efficient_mode == True

    def test_agent_efficient_mode_can_disable(self):
        """测试可以禁用高效模式"""
        from simple_agent.core.agent import Agent

        agent = Agent(enable_efficient_mode=False)

        assert agent.enable_efficient_mode == False

    def test_agent_has_intent_router_when_enabled(self):
        """测试启用时有 IntentRouter"""
        from simple_agent.core.agent import Agent

        agent = Agent(enable_efficient_mode=True)

        assert hasattr(agent, '_intent_router')
        assert agent._intent_router is not None

    def test_agent_no_intent_router_when_disabled(self):
        """测试禁用时无 IntentRouter"""
        from simple_agent.core.agent import Agent

        agent = Agent(enable_efficient_mode=False)

        assert agent._intent_router is None

    def test_agent_has_run_efficient_method(self):
        """测试 Agent 有 _run_efficient 方法"""
        from simple_agent.core.agent import Agent

        assert hasattr(Agent, '_run_efficient')

    def test_agent_has_run_original_method(self):
        """测试 Agent 有 _run_original 方法"""
        from simple_agent.core.agent import Agent

        assert hasattr(Agent, '_run_original')


class TestIntegration:
    """集成测试"""

    def test_all_components_importable(self):
        """测试所有组件可导入"""
        from simple_agent.core.intent_router import IntentRouter, IntentResult
        from simple_agent.core.efficient_strategy import EfficientPlanStrategy
        from simple_agent.core.agent import Agent

        assert IntentRouter is not None
        assert IntentResult is not None
        assert EfficientPlanStrategy is not None
        assert Agent is not None

    def test_strategy_factory_has_efficient_strategy(self):
        """测试 StrategyFactory 包含高效策略"""
        from simple_agent.core.strategies import StrategyFactory

        strategies = StrategyFactory.list_strategies()

        assert "efficient" in strategies or "efficient_plan" in strategies

    def test_router_with_real_agent(self):
        """测试真实 Agent 与路由器集成"""
        from simple_agent.core.agent import Agent
        from simple_agent.core.tool import BaseTool, ToolResult

        class MockTool(BaseTool):
            @property
            def name(self):
                return "MockTool"

            @property
            def description(self):
                return "Mock"

            @property
            def parameters(self):
                return {"type": "object", "properties": {}}

            def execute(self, **kwargs):
                return ToolResult(success=True, output="done")

            def get_openai_tool_schema(self):
                return {"type": "function", "function": {"name": "MockTool"}}

        agent = Agent(tools=[MockTool()], enable_efficient_mode=True)

        # 检查意图路由器存在
        assert agent._intent_router is not None

        # 分类一个输入
        intent = agent._intent_router.classify("你好")
        assert intent.type == "simple"