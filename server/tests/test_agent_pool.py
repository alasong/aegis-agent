"""
测试 Agent Pool 与 Context Pool
"""

import pytest
import time
from simple_agent.core.agent_pool import (
    StatelessAgentPool,
    ContextTemplatePool,
    ParallelAgentExecutor,
)
from simple_agent.core.context_space import (
    AgentContext,
    AgentConfig,
    SessionContext,
    MemoryMode,
)
from simple_agent.core.stateless_agent import StatelessAgent


class TestStatelessAgentPool:
    """测试 StatelessAgentPool"""

    def test_pool_create(self):
        """测试创建池"""
        pool = StatelessAgentPool(min_size=2, max_size=10)
        assert pool.total_size == 0
        assert pool.idle_count == 0
        assert pool.busy_count == 0

    def test_pool_warm_up(self):
        """测试预热"""
        pool = StatelessAgentPool(min_size=2, max_size=10)
        pool.warm_up(5)

        assert pool.total_size == 5
        assert pool.idle_count == 5
        assert pool.busy_count == 0

    def test_pool_acquire_release(self):
        """测试获取和释放"""
        pool = StatelessAgentPool(min_size=2, max_size=10)
        pool.warm_up(3)

        # 创建上下文
        config = AgentConfig(
            agent_type="developer",
            system_prompt="开发者",
        )
        context = AgentContext(config)

        # 获取
        agent = pool.acquire("developer", context)
        assert agent is not None
        assert agent.agent_type == "developer"
        assert pool.busy_count == 1
        assert pool.idle_count == 2

        # 释放
        pool.release(agent)
        assert pool.busy_count == 0
        assert pool.idle_count == 3

    def test_pool_acquire_auto_create(self):
        """测试自动创建"""
        pool = StatelessAgentPool(min_size=0, max_size=5)

        config = AgentConfig(
            agent_type="tester",
            system_prompt="测试者",
        )
        context = AgentContext(config)

        # 池为空，自动创建
        agent = pool.acquire("tester", context)
        assert agent is not None
        assert pool.total_size == 1
        assert pool.busy_count == 1

        pool.release(agent)

    def test_pool_max_size_limit(self):
        """测试最大限制"""
        pool = StatelessAgentPool(min_size=0, max_size=2)
        pool.warm_up(2)

        config = AgentConfig(
            agent_type="dev",
            system_prompt="dev",
        )

        # 获取两个
        agent1 = pool.acquire("dev", AgentContext(config))
        agent2 = pool.acquire("dev", AgentContext(config))

        assert pool.busy_count == 2

        # 释放
        pool.release(agent1)
        pool.release(agent2)
        assert pool.idle_count == 2

    def test_pool_release_clears_state(self):
        """测试释放时清理状态"""
        pool = StatelessAgentPool(min_size=1, max_size=5)
        pool.warm_up(1)

        config = AgentConfig(
            agent_type="dev",
            system_prompt="dev",
        )
        context = AgentContext(config)

        agent = pool.acquire("dev", context)
        agent.set_state("test_key", "test_value")
        assert agent.get_state("test_key") == "test_value"

        # 释放后状态清理
        pool.release(agent)
        assert agent.get_state("test_key") is None
        assert agent.has_context() is False

    def test_pool_stats(self):
        """测试统计信息"""
        pool = StatelessAgentPool(min_size=1, max_size=10)
        pool.warm_up(3)

        config = AgentConfig(
            agent_type="dev",
            system_prompt="dev",
        )

        agent = pool.acquire("dev", AgentContext(config))

        stats = pool.get_stats()
        assert stats["created"] == 3
        assert stats["acquired"] == 1
        assert stats["total_size"] == 3
        assert stats["busy_count"] == 1

        pool.release(agent)
        stats = pool.get_stats()
        assert stats["released"] == 1

    def test_pool_shrink(self):
        """测试缩减"""
        pool = StatelessAgentPool(min_size=1, max_size=10)
        pool.warm_up(5)

        assert pool.idle_count == 5

        pool.shrink(2)
        assert pool.idle_count == 2

        pool.shrink()  # 默认缩减到 min_size
        assert pool.idle_count == 1

    def test_pool_multiple_acquire_release(self):
        """测试多次获取释放"""
        pool = StatelessAgentPool(min_size=2, max_size=10)
        pool.warm_up(3)

        config = AgentConfig(
            agent_type="dev",
            system_prompt="dev",
        )

        # 多次获取释放
        for _ in range(10):
            agent = pool.acquire("dev", AgentContext(config))
            assert agent is not None
            pool.release(agent)

        stats = pool.get_stats()
        assert stats["acquired"] == 10
        assert stats["released"] == 10


class TestContextTemplatePool:
    """测试 ContextTemplatePool"""

    def test_pool_create(self):
        """测试创建池"""
        pool = ContextTemplatePool()
        assert len(pool.list_templates()) == 0

    def test_pool_register(self):
        """测试注册模板"""
        pool = ContextTemplatePool()

        config = AgentConfig(
            agent_type="custom",
            system_prompt="自定义 Agent",
            tools=["BashTool"],
            max_iterations=20,
        )

        pool.register("custom", config)

        templates = pool.list_templates()
        assert "custom" in templates

        retrieved = pool.get_template("custom")
        assert retrieved is not None
        assert retrieved.agent_type == "custom"

    def test_pool_bind(self):
        """测试绑定上下文"""
        pool = ContextTemplatePool()

        config = AgentConfig(
            agent_type="developer",
            system_prompt="你是开发者",
            tools=["BashTool"],
            memory_mode=MemoryMode.SHARED,
        )

        pool.register("developer", config)

        # 创建 Session 作为 parent
        session = SessionContext("session123")

        # 绑定
        context = pool.bind("developer", parent=session)

        assert context is not None
        assert context.agent_type == "developer"
        assert context.parent == session

    def test_pool_bind_unknown_type(self):
        """测试绑定未知类型"""
        pool = ContextTemplatePool()

        with pytest.raises(ValueError, match="未知的 Agent 类型"):
            pool.bind("unknown_type")

    def test_pool_warm_up(self):
        """测试预热"""
        pool = ContextTemplatePool()

        pool.register("dev", AgentConfig(
            agent_type="dev",
            system_prompt="dev",
        ))
        pool.register("tester", AgentConfig(
            agent_type="tester",
            system_prompt="tester",
        ))

        pool.warm_up(["dev", "tester"])

        stats = pool.get_stats()
        assert stats["template_count"] == 2

    def test_pool_register_defaults(self):
        """测试注册默认模板"""
        pool = ContextTemplatePool()
        pool.register_defaults()

        templates = pool.list_templates()
        assert "developer" in templates
        assert "tester" in templates
        assert "reviewer" in templates

    def test_pool_stats(self):
        """测试统计信息"""
        pool = ContextTemplatePool()

        pool.register("dev", AgentConfig(
            agent_type="dev",
            system_prompt="dev",
        ))

        stats = pool.get_stats()
        assert stats["registered"] == 1

        pool.bind("dev")
        stats = pool.get_stats()
        assert stats["bound"] == 1

    def test_pool_clear(self):
        """测试清空"""
        pool = ContextTemplatePool()

        pool.register("dev", AgentConfig(
            agent_type="dev",
            system_prompt="dev",
        ))

        assert len(pool.list_templates()) == 1

        pool.clear()
        assert len(pool.list_templates()) == 0


class TestParallelAgentExecutor:
    """测试 ParallelAgentExecutor"""

    def test_executor_create(self):
        """测试创建执行器"""
        agent_pool = StatelessAgentPool(min_size=2, max_size=10)
        context_pool = ContextTemplatePool()

        executor = ParallelAgentExecutor(agent_pool, context_pool)
        assert executor is not None

    def test_executor_sequential(self):
        """测试顺序执行"""
        agent_pool = StatelessAgentPool(min_size=3, max_size=10)
        agent_pool.warm_up(3)

        context_pool = ContextTemplatePool()
        context_pool.register("dev", AgentConfig(
            agent_type="dev",
            system_prompt="dev",
        ))
        context_pool.register("tester", AgentConfig(
            agent_type="tester",
            system_prompt="tester",
        ))

        executor = ParallelAgentExecutor(agent_pool, context_pool)

        tasks = [
            {"agent_type": "dev", "input": "任务1"},
            {"agent_type": "tester", "input": "任务2"},
            {"agent_type": "dev", "input": "任务3"},
        ]

        results = executor.execute_sequential(tasks)

        assert len(results) == 3
        assert all(r["success"] for r in results)

        # 验证池状态
        stats = executor.get_pool_stats()
        assert stats["agent_pool"]["busy_count"] == 0  # 全部释放

    def test_executor_pool_stats(self):
        """测试池统计"""
        agent_pool = StatelessAgentPool(min_size=2, max_size=10)
        context_pool = ContextTemplatePool()

        executor = ParallelAgentExecutor(agent_pool, context_pool)

        stats = executor.get_pool_stats()
        assert "agent_pool" in stats
        assert "context_pool" in stats


class TestIntegration:
    """集成测试"""

    def test_full_workflow(self):
        """测试完整工作流"""
        # 1. 创建池
        agent_pool = StatelessAgentPool(min_size=3, max_size=10)
        agent_pool.warm_up(3)

        context_pool = ContextTemplatePool()
        context_pool.register_defaults()

        # 2. 创建 Session
        session = SessionContext("session_integration")

        # 3. 执行任务
        executor = ParallelAgentExecutor(agent_pool, context_pool)

        tasks = [
            {"agent_type": "developer", "input": "开发功能"},
            {"agent_type": "tester", "input": "测试功能"},
        ]

        results = executor.execute_sequential(tasks, session)

        assert len(results) == 2
        assert all(r["success"] for r in results)

        # 4. 验证资源释放
        assert agent_pool.busy_count == 0
        assert agent_pool.idle_count == 3

    def test_context_inheritance_with_pool(self):
        """测试池化上下文继承"""
        agent_pool = StatelessAgentPool(min_size=1, max_size=5)
        context_pool = ContextTemplatePool()

        context_pool.register("dev", AgentConfig(
            agent_type="dev",
            system_prompt="dev",
            memory_mode=MemoryMode.SHARED,
        ))

        # 创建 Session 并添加记忆
        session = SessionContext("session_test")
        session.add_memory({"role": "user", "content": "全局消息"})

        # 绑定上下文
        context = context_pool.bind("dev", parent=session)

        # 获取 Agent
        agent = agent_pool.acquire("dev", context)

        # 验证继承
        memory = agent.get_memory()
        assert len(memory) == 1

        agent_pool.release(agent)

    def test_pool_exhaustion_and_recovery(self):
        """测试池耗尽和恢复"""
        agent_pool = StatelessAgentPool(min_size=0, max_size=2)

        config = AgentConfig(
            agent_type="dev",
            system_prompt="dev",
        )

        # 获取所有 Agent
        agent1 = agent_pool.acquire("dev", AgentContext(config))
        agent2 = agent_pool.acquire("dev", AgentContext(config))

        assert agent_pool.busy_count == 2
        assert agent_pool.idle_count == 0

        # 释放一个
        agent_pool.release(agent1)
        assert agent_pool.busy_count == 1
        assert agent_pool.idle_count == 1

        # 可以再次获取
        agent3 = agent_pool.acquire("dev", AgentContext(config))
        assert agent_pool.busy_count == 2

        agent_pool.release(agent2)
        agent_pool.release(agent3)


class TestConcurrency:
    """并发测试"""

    def test_concurrent_acquire(self):
        """测试并发获取"""
        import threading

        pool = StatelessAgentPool(min_size=5, max_size=10)
        pool.warm_up(5)

        config = AgentConfig(
            agent_type="dev",
            system_prompt="dev",
        )

        acquired = []
        lock = threading.Lock()

        def acquire_agent():
            context = AgentContext(config)
            agent = pool.acquire("dev", context)
            with lock:
                acquired.append(agent)
            time.sleep(0.1)  # 模拟工作
            pool.release(agent)

        threads = [threading.Thread(target=acquire_agent) for _ in range(5)]

        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert len(acquired) == 5
        assert pool.busy_count == 0
        assert pool.idle_count == 5

    def test_pool_thread_safety(self):
        """测试线程安全"""
        import threading

        pool = StatelessAgentPool(min_size=2, max_size=20)
        pool.warm_up(5)

        config = AgentConfig(
            agent_type="dev",
            system_prompt="dev",
        )

        errors = []

        def stress_test():
            try:
                for _ in range(10):
                    context = AgentContext(config)
                    agent = pool.acquire("dev", context, timeout=5)
                    agent.set_state("key", "value")
                    pool.release(agent)
            except Exception as e:
                errors.append(e)

        threads = [threading.Thread(target=stress_test) for _ in range(3)]

        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert len(errors) == 0
        stats = pool.get_stats()
        assert stats["acquired"] == 30
        assert stats["released"] == 30

    def test_pool_acquire_timeout(self):
        """测试获取超时"""
        pool = StatelessAgentPool(min_size=0, max_size=1)
        pool.warm_up(1)

        config = AgentConfig(
            agent_type="dev",
            system_prompt="dev",
        )

        # 获取唯一的 Agent
        agent1 = pool.acquire("dev", AgentContext(config))
        assert pool.busy_count == 1
        assert pool.idle_count == 0

        # 尝试再次获取，应该超时
        with pytest.raises(TimeoutError, match="获取 Agent 超时"):
            pool.acquire("dev", AgentContext(config), timeout=0.3)

        pool.release(agent1)
        assert pool.idle_count == 1

    def test_pool_acquire_waits_for_release(self):
        """测试等待释放后获取"""
        import threading
        import time

        pool = StatelessAgentPool(min_size=0, max_size=1)
        pool.warm_up(1)

        config = AgentConfig(
            agent_type="dev",
            system_prompt="dev",
        )

        # 获取唯一的 Agent
        agent1 = pool.acquire("dev", AgentContext(config))

        acquired_agent = []
        error = []

        def wait_and_acquire():
            try:
                # 等待并获取
                agent = pool.acquire("dev", AgentContext(config), timeout=5)
                acquired_agent.append(agent)
                pool.release(agent)
            except Exception as e:
                error.append(e)

        # 启动等待线程
        thread = threading.Thread(target=wait_and_acquire)
        thread.start()

        # 短暂等待后释放
        time.sleep(0.2)
        pool.release(agent1)

        thread.join(timeout=2)

        assert len(error) == 0
        assert len(acquired_agent) == 1

    def test_pool_release_not_in_busy(self):
        """测试释放不在 busy 中的 Agent"""
        pool = StatelessAgentPool(min_size=1, max_size=5)

        # 创建一个不属于池的 Agent
        external_agent = StatelessAgent()

        # 尝试释放，应该安全忽略
        pool.release(external_agent)

        # 池状态不变
        assert pool.busy_count == 0
        assert pool.idle_count == 0

    def test_pool_release_double(self):
        """测试重复释放"""
        pool = StatelessAgentPool(min_size=1, max_size=5)
        pool.warm_up(1)

        config = AgentConfig(
            agent_type="dev",
            system_prompt="dev",
        )

        agent = pool.acquire("dev", AgentContext(config))
        pool.release(agent)

        # 重复释放应该安全
        pool.release(agent)

        assert pool.busy_count == 0
        assert pool.idle_count == 1

    def test_pool_peak_busy_tracking(self):
        """测试峰值跟踪"""
        pool = StatelessAgentPool(min_size=0, max_size=5)
        pool.warm_up(3)

        config = AgentConfig(
            agent_type="dev",
            system_prompt="dev",
        )

        agents = []
        for _ in range(3):
            agents.append(pool.acquire("dev", AgentContext(config)))

        stats = pool.get_stats()
        assert stats["peak_busy"] == 3

        for agent in agents:
            pool.release(agent)

        stats = pool.get_stats()
        assert stats["peak_busy"] == 3  # 峰值保持

    def test_pool_warm_up_respects_max_size(self):
        """测试预热不超过最大限制"""
        pool = StatelessAgentPool(min_size=0, max_size=3)
        pool.warm_up(10)  # 尝试创建 10 个

        # 应该只创建 max_size 个
        assert pool.total_size == 3

    def test_pool_acquire_creates_when_below_max(self):
        """测试低于上限时自动创建"""
        pool = StatelessAgentPool(min_size=0, max_size=5)

        config = AgentConfig(
            agent_type="dev",
            system_prompt="dev",
        )

        # 池为空，应该自动创建
        agent1 = pool.acquire("dev", AgentContext(config))
        agent2 = pool.acquire("dev", AgentContext(config))

        assert pool.total_size == 2
        assert pool.busy_count == 2

        pool.release(agent1)
        pool.release(agent2)