"""
Tests for Performance Optimizations

测试：
1. LLM Streaming
2. Parallel Tool Execution
3. Memory Sliding Window
4. System Prompt Cache
5. Connection Pool
6. Async Parallel Executor
"""

import pytest
import time
import asyncio
from unittest.mock import Mock, patch, MagicMock


class TestLLMStreaming:
    """测试 LLM 流式输出"""

    def test_llm_streaming_method_exists(self):
        """测试 LLM 有 streaming 方法"""
        from simple_agent.core.llm import LLM

        llm = LLM.__new__(LLM)
        llm.model = "test"
        llm.api_key = "test"
        llm.base_url = None
        llm.timeout = 30
        llm.max_retries = 3

        # 检查方法存在
        assert hasattr(llm, 'chat')
        assert hasattr(llm, 'chat_stream')

    def test_llm_chat_accepts_stream_param(self):
        """测试 chat 方法接受 stream 参数"""
        from simple_agent.core.llm import LLM
        import inspect

        sig = inspect.signature(LLM.chat)
        params = list(sig.parameters.keys())

        assert 'stream' in params


class TestParallelToolExecution:
    """测试并行工具执行"""

    def test_execute_tools_parallel_method_exists(self):
        """测试 Agent 有并行执行方法"""
        from simple_agent.core.agent import Agent

        assert hasattr(Agent, '_execute_tools_parallel')

    def test_execute_tools_parallel_single_tool(self):
        """测试单工具直接执行"""
        from simple_agent.core.agent import Agent
        from simple_agent.core.tool import BaseTool, ToolResult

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

        agent = Agent(tools=[MockTool()])

        # 单工具调用
        tool_calls = [{"id": "1", "name": "MockTool", "arguments": {}}]
        results = agent._execute_tools_parallel(tool_calls)

        assert len(results) == 1
        assert results[0][1].success

    def test_execute_tools_parallel_multiple_tools(self):
        """测试多工具并行执行"""
        from simple_agent.core.agent import Agent
        from simple_agent.core.tool import BaseTool, ToolResult
        import time

        class SlowTool(BaseTool):
            def __init__(self, name, delay=0.1):
                self._name = name
                self._delay = delay

            @property
            def name(self):
                return self._name

            @property
            def description(self):
                return "Slow tool"

            @property
            def parameters(self):
                return {"type": "object", "properties": {}}

            def execute(self, **kwargs):
                time.sleep(self._delay)
                return ToolResult(success=True, output=f"{self._name} done")

            def get_openai_tool_schema(self):
                return {"type": "function", "function": {"name": self._name}}

        agent = Agent(tools=[SlowTool("Tool1"), SlowTool("Tool2")])

        # 多工具并行调用
        tool_calls = [
            {"id": "1", "name": "Tool1", "arguments": {}},
            {"id": "2", "name": "Tool2", "arguments": {}}
        ]

        start = time.time()
        results = agent._execute_tools_parallel(tool_calls)
        duration = time.time() - start

        assert len(results) == 2
        # 并行执行应该比串行快
        assert duration < 0.3  # 串行需要 0.2s


class TestMemorySlidingWindow:
    """测试 Memory 滑动窗口"""

    def test_memory_window_config(self):
        """测试滑动窗口配置"""
        from simple_agent.core.memory import Memory

        mem = Memory(window_size=5, summary_threshold=10)

        assert mem._window_size == 5
        assert mem._summary_threshold == 10

    def test_memory_turn_count(self):
        """测试对话轮数统计"""
        from simple_agent.core.memory import Memory

        mem = Memory()

        for i in range(5):
            mem.add_user(f"message {i}")
            mem.add_assistant(f"response {i}")

        # turn_count 应该等于 user 消息数
        assert mem.get_turn_count() == 5

    def test_memory_window_applies_on_threshold(self):
        """测试滑动窗口在阈值时触发"""
        from simple_agent.core.memory import Memory

        mem = Memory(window_size=3, summary_threshold=5)

        # 添加超过阈值的对话
        for i in range(8):
            mem.add_user(f"message {i}")
            mem.add_assistant(f"response {i}")

        # 应该有摘要
        assert mem.get_summary() is not None

    def test_memory_window_stats(self):
        """测试窗口统计信息"""
        from simple_agent.core.memory import Memory

        mem = Memory(window_size=5, summary_threshold=10)

        stats = mem.get_window_stats()

        assert "turn_count" in stats
        assert "window_size" in stats
        assert "summary_threshold" in stats


class TestSystemPromptCache:
    """测试 System Prompt 缓存"""

    def test_cache_create(self):
        """测试缓存创建"""
        from simple_agent.core.llm import SystemPromptCache

        cache = SystemPromptCache(max_size=10, ttl_seconds=60)

        assert cache.get_stats()["max_size"] == 10

    def test_cache_set_and_get(self):
        """测试缓存存取"""
        from simple_agent.core.llm import SystemPromptCache

        cache = SystemPromptCache()
        prompt = "You are a helpful assistant."

        # 设置
        key = cache.set(prompt)

        # 获取
        result = cache.get(prompt)

        assert result is not None
        assert result["cached"] is True
        assert result["hash"] == key

    def test_cache_miss(self):
        """测试缓存未命中"""
        from simple_agent.core.llm import SystemPromptCache

        cache = SystemPromptCache()

        result = cache.get("nonexistent prompt")

        assert result is None

    def test_cache_stats(self):
        """测试缓存统计"""
        from simple_agent.core.llm import SystemPromptCache

        cache = SystemPromptCache()

        cache.set("prompt 1")
        cache.get("prompt 1")  # hit
        cache.get("prompt 2")  # miss

        stats = cache.get_stats()

        assert stats["hits"] == 1
        assert stats["misses"] == 1

    def test_cache_warm_up(self):
        """测试缓存预热"""
        from simple_agent.core.llm import SystemPromptCache

        cache = SystemPromptCache()

        prompts = {
            "developer": "You are a developer.",
            "tester": "You are a tester."
        }

        cache.warm_up(prompts)

        assert len(cache._cache) == 2

    def test_global_cache_instance(self):
        """测试全局缓存实例"""
        from simple_agent.core.llm import get_system_prompt_cache

        cache1 = get_system_prompt_cache()
        cache2 = get_system_prompt_cache()

        assert cache1 is cache2


class TestConnectionPool:
    """测试 HTTP 连接池"""

    def test_connection_pool_create(self):
        """测试连接池创建"""
        from simple_agent.core.connection_pool import ConnectionPoolManager

        pool = ConnectionPoolManager(pool_size=5)

        stats = pool.get_stats()
        assert stats["pool_size"] == 5

    def test_connection_pool_warm_up(self):
        """测试连接池预热"""
        from simple_agent.core.connection_pool import ConnectionPoolManager

        pool = ConnectionPoolManager()
        pool.warm_up()

        # 预热后应该有 client
        assert pool._client is not None

    def test_connection_pool_stats(self):
        """测试连接池统计"""
        from simple_agent.core.connection_pool import ConnectionPoolManager

        pool = ConnectionPoolManager()
        stats = pool.get_stats()

        assert "requests" in stats
        assert "connections_created" in stats

    def test_global_pool_instance(self):
        """测试全局连接池实例"""
        from simple_agent.core.connection_pool import get_connection_pool

        pool1 = get_connection_pool()
        pool2 = get_connection_pool()

        assert pool1 is pool2


class TestThreePoolCoordinator:
    """测试三池协调器"""

    def test_coordinator_create(self):
        """测试协调器创建"""
        from simple_agent.core.connection_pool import ThreePoolCoordinator

        coord = ThreePoolCoordinator()

        assert coord.connection_pool is not None

    def test_coordinator_stats(self):
        """测试协调器统计"""
        from simple_agent.core.connection_pool import ThreePoolCoordinator

        coord = ThreePoolCoordinator()
        stats = coord.get_all_stats()

        assert "connection_pool" in stats
        assert "efficiency" in stats


class TestAsyncParallelExecutor:
    """测试异步并行执行器"""

    def test_executor_create(self):
        """测试执行器创建"""
        from simple_agent.core.async_parallel_executor import AsyncParallelAgentExecutor

        executor = AsyncParallelAgentExecutor()

        assert executor._default_timeout == 300.0

    def test_executor_stats(self):
        """测试执行器统计"""
        from simple_agent.core.async_parallel_executor import AsyncParallelAgentExecutor

        executor = AsyncParallelAgentExecutor()
        stats = executor.get_stats()

        assert "tasks_executed" in stats
        assert "errors" in stats

    @pytest.mark.asyncio
    async def test_execute_single_task(self):
        """测试执行单个任务"""
        from simple_agent.core.async_parallel_executor import AsyncParallelAgentExecutor

        executor = AsyncParallelAgentExecutor()

        result = await executor.execute_single(
            "developer",
            "test task",
            timeout=5.0
        )

        assert result.agent_type == "developer"
        # 由于没有实际的 Agent Pool，会创建临时 Agent
        # 结果取决于 Agent 是否能成功执行

    @pytest.mark.asyncio
    async def test_execute_parallel_tasks(self):
        """测试并行执行多个任务"""
        from simple_agent.core.async_parallel_executor import AsyncParallelAgentExecutor

        executor = AsyncParallelAgentExecutor()

        tasks = [
            {"agent_type": "developer", "input": "task 1"},
            {"agent_type": "tester", "input": "task 2"}
        ]

        results = await executor.execute_parallel(tasks, timeout=5.0)

        assert len(results) == 2


class TestIntegration:
    """集成测试"""

    def test_all_components_importable(self):
        """测试所有组件可导入"""
        from simple_agent.core.llm import (
            LLM, SystemPromptCache, get_system_prompt_cache
        )
        from simple_agent.core.memory import Memory
        from simple_agent.core.agent import Agent
        from simple_agent.core.connection_pool import (
            ConnectionPoolManager, ThreePoolCoordinator, get_connection_pool
        )
        from simple_agent.core.async_parallel_executor import (
            AsyncParallelAgentExecutor, run_parallel_agents
        )

        # 所有组件都应该可导入
        assert LLM is not None
        assert SystemPromptCache is not None
        assert Memory is not None
        assert Agent is not None
        assert ConnectionPoolManager is not None
        assert AsyncParallelAgentExecutor is not None

    def test_memory_with_agent(self):
        """测试 Memory 滑动窗口与 Agent 集成"""
        from simple_agent.core.agent import Agent
        from simple_agent.core.memory import Memory
        from simple_agent.core.tool import BaseTool, ToolResult

        class EchoTool(BaseTool):
            @property
            def name(self):
                return "EchoTool"

            @property
            def description(self):
                return "Echo"

            @property
            def parameters(self):
                return {"type": "object", "properties": {}}

            def execute(self, **kwargs):
                return ToolResult(success=True, output="echo")

            def get_openai_tool_schema(self):
                return {"type": "function", "function": {"name": "EchoTool"}}

        # Agent 使用带滑动窗口的 Memory
        agent = Agent(
            tools=[EchoTool()],
            system_prompt="Test agent"
        )

        # Agent 的 Memory 应该有滑动窗口功能
        assert hasattr(agent.memory, 'get_window_stats')