"""
测试 AgentContext - 横向上下文切换
"""

import pytest
from simple_agent.core.context_space import (
    AgentContext,
    AgentConfig,
    AgentContextFactory,
    SessionContext,
    UserContext,
    MemoryMode,
    ContextLevel,
)
from simple_agent.core.stateless_agent import (
    StatelessAgent,
    StatelessAgentManager,
)


class TestAgentConfig:
    """测试 AgentConfig 配置"""

    def test_agent_config_create(self):
        """测试创建配置"""
        config = AgentConfig(
            agent_type="developer",
            system_prompt="你是开发者...",
            tools=["BashTool", "ReadFileTool"],
            max_iterations=15,
            memory_mode=MemoryMode.SHARED,
        )
        assert config.agent_type == "developer"
        assert config.system_prompt == "你是开发者..."
        assert len(config.tools) == 2
        assert config.max_iterations == 15
        assert config.memory_mode == MemoryMode.SHARED

    def test_agent_config_default(self):
        """测试默认值"""
        config = AgentConfig(
            agent_type="test",
            system_prompt="test prompt",
        )
        assert config.tools == []
        assert config.max_iterations == 10
        assert config.memory_mode == MemoryMode.SHARED
        assert config.llm_config is None


class TestAgentContext:
    """测试 AgentContext"""

    def test_agent_context_create(self):
        """测试创建 AgentContext"""
        config = AgentConfig(
            agent_type="developer",
            system_prompt="你是资深开发者...",
            tools=["BashTool"],
            max_iterations=15,
        )
        context = AgentContext(config)
        assert context.agent_type == "developer"
        assert context.level == ContextLevel.AGENT
        assert context.system_prompt == "你是资深开发者..."
        assert "BashTool" in context.tools

    def test_agent_context_with_session_parent(self):
        """测试 AgentContext 关联 Session"""
        user = UserContext("user123")
        session = SessionContext("session123", user)
        config = AgentConfig(
            agent_type="developer",
            system_prompt="开发者",
            memory_mode=MemoryMode.SHARED,
        )
        context = AgentContext(config, parent=session)
        assert context.parent == session
        assert context.memory_mode == MemoryMode.SHARED

    def test_agent_context_memory_shared(self):
        """测试 SHARED 记忆模式"""
        session = SessionContext("session123")
        session.add_memory({"role": "user", "content": "你好"})
        session.add_memory({"role": "assistant", "content": "你好！"})

        config = AgentConfig(
            agent_type="developer",
            system_prompt="开发者",
            memory_mode=MemoryMode.SHARED,
        )
        context = AgentContext(config, parent=session)

        # 获取记忆应该返回 Session 的记忆
        memory = context.get_memory()
        assert len(memory) == 2
        assert memory[0]["role"] == "user"

    def test_agent_context_memory_isolated(self):
        """测试 ISOLATED 记忆模式"""
        session = SessionContext("session123")
        session.add_memory({"role": "user", "content": "Session 记忆"})

        config = AgentConfig(
            agent_type="reviewer",
            system_prompt="审查者",
            memory_mode=MemoryMode.ISOLATED,
        )
        context = AgentContext(config, parent=session)

        # 初始没有记忆
        memory = context.get_memory()
        assert len(memory) == 0

        # 添加隔离记忆
        context.add_memory({"role": "user", "content": "审查请求"})
        context.add_memory({"role": "assistant", "content": "审查结果"})

        # 只能看到自己的记忆
        memory = context.get_memory()
        assert len(memory) == 2
        assert memory[0]["content"] == "审查请求"

        # Session 记忆不受影响
        session_memory = session.get_memory()
        assert len(session_memory) == 1

    def test_agent_context_memory_hybrid(self):
        """测试 HYBRID 记忆模式"""
        session = SessionContext("session123")
        session.add_memory({"role": "user", "content": "共享消息"})

        config = AgentConfig(
            agent_type="planner",
            system_prompt="规划者",
            memory_mode=MemoryMode.HYBRID,
        )
        context = AgentContext(config, parent=session)

        # 可以读取 Session 记忆
        memory = context.get_memory()
        assert len(memory) == 1
        assert memory[0]["content"] == "共享消息"

        # 写入私有记忆
        context.add_memory({"role": "assistant", "content": "私有笔记"})

        # 可以看到共享 + 私有
        memory = context.get_memory()
        assert len(memory) == 2

        # Session 记忆不受影响
        assert len(session.get_memory()) == 1

    def test_agent_context_clear_isolated_memory(self):
        """测试清空隔离记忆"""
        config = AgentConfig(
            agent_type="reviewer",
            system_prompt="审查者",
            memory_mode=MemoryMode.ISOLATED,
        )
        context = AgentContext(config)
        context.add_memory({"role": "user", "content": "test"})
        assert len(context.get_memory()) == 1

        context.clear_isolated_memory()
        assert len(context.get_memory()) == 0

    def test_agent_context_serialization(self):
        """测试序列化"""
        config = AgentConfig(
            agent_type="reviewer",
            system_prompt="审查者",
            tools=["ReadFileTool"],
            max_iterations=15,
            memory_mode=MemoryMode.ISOLATED,  # ISOLATED 模式才有独立记忆
        )
        context = AgentContext(config)
        context.add_memory({"role": "user", "content": "test"})

        data = context.to_dict()
        assert data["agent_type"] == "reviewer"
        assert data["isolated_memory_count"] == 1  # ISOLATED 模式才计数

        restored = AgentContext.from_dict(data)
        assert restored.agent_type == "reviewer"


class TestAgentContextFactory:
    """测试 AgentContextFactory"""

    def test_factory_create_developer(self):
        """测试创建 developer"""
        context = AgentContextFactory.create("developer")
        assert context.agent_type == "developer"
        assert len(context.tools) > 0
        assert context.memory_mode == MemoryMode.SHARED

    def test_factory_create_with_parent(self):
        """测试带父上下文创建"""
        session = SessionContext("session123")
        context = AgentContextFactory.create("developer", parent=session)
        assert context.parent == session

    def test_factory_unknown_type(self):
        """测试未知类型"""
        with pytest.raises(ValueError, match="未知的 Agent 类型"):
            AgentContextFactory.create("unknown_type")

    def test_factory_list_templates(self):
        """测试列出模板"""
        templates = AgentContextFactory.list_templates()
        assert "developer" in templates
        assert "tester" in templates
        assert "reviewer" in templates
        assert "cli" in templates

    def test_factory_register_template(self):
        """测试注册自定义模板"""
        config = AgentConfig(
            agent_type="custom_agent",
            system_prompt="自定义 Agent",
            tools=["BashTool"],
            max_iterations=20,
            memory_mode=MemoryMode.ISOLATED,
        )
        AgentContextFactory.register_template("custom_agent", config)

        context = AgentContextFactory.create("custom_agent")
        assert context.agent_type == "custom_agent"
        assert context.memory_mode == MemoryMode.ISOLATED

    def test_factory_get_template(self):
        """测试获取模板配置"""
        template = AgentContextFactory.get_template("developer")
        assert template is not None
        assert template.agent_type == "developer"


class TestStatelessAgent:
    """测试 StatelessAgent"""

    def test_stateless_agent_create(self):
        """测试创建无状态 Agent"""
        agent = StatelessAgent()
        assert not agent.has_context()
        assert agent.agent_type is None

    def test_stateless_agent_switch_context(self):
        """测试切换上下文"""
        agent = StatelessAgent()
        context = AgentContextFactory.create("developer")

        agent.switch_context(context)
        assert agent.has_context()
        assert agent.agent_type == "developer"

    def test_stateless_agent_switch_invalid(self):
        """测试无效上下文"""
        agent = StatelessAgent()
        with pytest.raises(ValueError):
            agent.switch_context(None)

    def test_stateless_agent_memory_shared(self):
        """测试共享记忆"""
        session = SessionContext("session123")
        session.add_memory({"role": "user", "content": "session msg"})

        agent = StatelessAgent()
        context = AgentContextFactory.create("developer", parent=session)
        agent.switch_context(context)

        memory = agent.get_memory()
        assert len(memory) == 1

    def test_stateless_agent_memory_operations(self):
        """测试记忆操作"""
        agent = StatelessAgent()
        # 使用 reviewer（ISOLATED 模式）才能独立存储记忆
        context = AgentContextFactory.create("reviewer")
        agent.switch_context(context)

        agent.add_memory({"role": "user", "content": "test"})
        agent.add_memory({"role": "assistant", "content": "response"})

        memory = agent.get_memory()
        assert len(memory) == 2

    def test_stateless_agent_state_management(self):
        """测试临时状态管理"""
        agent = StatelessAgent()
        agent.set_state("key1", "value1")
        agent.set_state("key2", {"nested": True})

        assert agent.get_state("key1") == "value1"
        assert agent.get_state("key2")["nested"] is True
        assert agent.get_state("not_exist") is None
        assert agent.get_state("not_exist", "default") == "default"

        agent.clear_state()
        assert agent.get_state("key1") is None

    def test_stateless_agent_context_info(self):
        """测试上下文信息"""
        agent = StatelessAgent()

        # 无上下文
        info = agent.get_context_info()
        assert info["has_context"] is False

        # 有上下文
        context = AgentContextFactory.create("developer")
        agent.switch_context(context)
        info = agent.get_context_info()
        assert info["has_context"] is True
        assert info["agent_type"] == "developer"

    def test_stateless_agent_repr(self):
        """测试字符串表示"""
        agent = StatelessAgent()
        assert "no_context" in repr(agent)

        context = AgentContextFactory.create("developer")
        agent.switch_context(context)
        assert "developer" in repr(agent)


class TestStatelessAgentManager:
    """测试 StatelessAgentManager"""

    def test_manager_create(self):
        """测试创建管理器"""
        manager = StatelessAgentManager()
        assert len(manager.list_sessions()) == 0

    def test_manager_get_or_create(self):
        """测试获取或创建"""
        manager = StatelessAgentManager()
        agent1 = manager.get_or_create("session1")
        agent2 = manager.get_or_create("session1")

        # 同一 session 返回同一个 Agent
        assert agent1 is agent2

        agent3 = manager.get_or_create("session2")
        assert agent1 is not agent3

    def test_manager_switch_agent_type(self):
        """测试切换 Agent 类型"""
        session = SessionContext("session1")
        manager = StatelessAgentManager()

        agent = manager.switch_agent_type("session1", "developer", session)
        assert agent.agent_type == "developer"

        # 切换到其他类型
        agent = manager.switch_agent_type("session1", "tester")
        assert agent.agent_type == "tester"

    def test_manager_remove(self):
        """测试移除"""
        manager = StatelessAgentManager()
        manager.get_or_create("session1")
        manager.remove("session1")
        assert len(manager.list_sessions()) == 0

    def test_manager_get_agent_info(self):
        """测试获取 Agent 信息"""
        manager = StatelessAgentManager()
        manager.switch_agent_type("session1", "developer")

        info = manager.get_agent_info("session1")
        assert info is not None
        assert info["agent_type"] == "developer"

        info = manager.get_agent_info("not_exist")
        assert info is None


class TestContextSwitchWorkflow:
    """测试上下文切换工作流"""

    def test_multi_agent_workflow(self):
        """测试多 Agent 工作流"""
        # 创建 Session
        session = SessionContext("session123")

        # 创建无状态 Agent
        agent = StatelessAgent()

        # 切换到 Developer
        dev_context = AgentContextFactory.create("developer", parent=session)
        agent.switch_context(dev_context)
        agent.add_memory({"role": "user", "content": "开发任务"})
        agent.add_memory({"role": "assistant", "content": "开发完成"})

        # 切换到 Tester（同一 Agent 实例）
        test_context = AgentContextFactory.create("tester", parent=session)
        agent.switch_context(test_context)
        agent.add_memory({"role": "user", "content": "测试请求"})

        # Session 记忆包含所有（因为是 SHARED 模式）
        session_memory = session.get_memory()
        assert len(session_memory) == 3  # 开发任务 + 开发完成 + 测试请求

    def test_isolated_reviewer_workflow(self):
        """测试隔离审查工作流"""
        session = SessionContext("session123")
        session.add_memory({"role": "user", "content": "全局消息"})

        agent = StatelessAgent()

        # Developer 共享记忆
        dev_context = AgentContextFactory.create("developer", parent=session)
        agent.switch_context(dev_context)
        memory = agent.get_memory()
        assert len(memory) == 1  # 能看到全局消息

        # Reviewer 独立记忆
        review_context = AgentContextFactory.create("reviewer", parent=session)
        agent.switch_context(review_context)
        memory = agent.get_memory()
        assert len(memory) == 0  # 看不到全局消息

        agent.add_memory({"role": "user", "content": "审查请求"})
        memory = agent.get_memory()
        assert len(memory) == 1  # 只能看到自己的记忆