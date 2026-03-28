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


class TestEdgeCases:
    """边界条件测试"""

    def test_agent_context_without_parent(self):
        """测试无父上下文的 AgentContext"""
        config = AgentConfig(
            agent_type="standalone",
            system_prompt="独立 Agent",
            memory_mode=MemoryMode.SHARED,
        )
        context = AgentContext(config)

        # 无父上下文时，SHARED 模式返回空记忆
        memory = context.get_memory()
        assert memory == []

    def test_agent_context_empty_tools(self):
        """测试空工具列表"""
        config = AgentConfig(
            agent_type="minimal",
            system_prompt="最小 Agent",
            tools=[],
        )
        context = AgentContext(config)
        assert context.tools == []

    def test_stateless_agent_switch_multiple_times(self):
        """测试多次切换上下文"""
        agent = StatelessAgent()

        # 切换多次
        for agent_type in ["developer", "tester", "reviewer", "developer"]:
            context = AgentContextFactory.create(agent_type)
            agent.switch_context(context)
            assert agent.agent_type == agent_type

    def test_stateless_agent_get_methods_without_context(self):
        """测试无上下文时的 get 方法"""
        agent = StatelessAgent()

        assert agent.get_memory() == []
        assert agent.get_system_prompt() is None
        assert agent.get_tools() == []
        assert agent.get_max_iterations() == 10
        assert agent.get_llm_config() == {}

    def test_agent_context_llm_config(self):
        """测试 LLM 配置"""
        llm_config = {
            "model": "gpt-4",
            "temperature": 0.7,
            "max_tokens": 2000,
        }
        config = AgentConfig(
            agent_type="custom",
            system_prompt="test",
            llm_config=llm_config,
        )
        context = AgentContext(config)

        assert context.get("llm_config") == llm_config


class TestMemoryConsistency:
    """记忆一致性测试"""

    def test_memory_not_shared_between_isolated_agents(self):
        """测试 ISOLATED 模式下记忆不共享"""
        session = SessionContext("session123")

        # 创建两个独立的 Agent
        config1 = AgentConfig(
            agent_type="reviewer1",
            system_prompt="审查者1",
            memory_mode=MemoryMode.ISOLATED,
        )
        config2 = AgentConfig(
            agent_type="reviewer2",
            system_prompt="审查者2",
            memory_mode=MemoryMode.ISOLATED,
        )

        context1 = AgentContext(config1, parent=session)
        context2 = AgentContext(config2, parent=session)

        # 各自添加记忆
        context1.add_memory({"role": "user", "content": "context1 消息"})
        context2.add_memory({"role": "user", "content": "context2 消息"})

        # 记忆不共享
        assert len(context1.get_memory()) == 1
        assert len(context2.get_memory()) == 1
        assert context1.get_memory()[0]["content"] == "context1 消息"
        assert context2.get_memory()[0]["content"] == "context2 消息"

    def test_shared_memory_sync_between_agents(self):
        """测试 SHARED 模式下记忆同步"""
        session = SessionContext("session123")

        config1 = AgentConfig(
            agent_type="dev1",
            system_prompt="开发者1",
            memory_mode=MemoryMode.SHARED,
        )
        config2 = AgentConfig(
            agent_type="dev2",
            system_prompt="开发者2",
            memory_mode=MemoryMode.SHARED,
        )

        context1 = AgentContext(config1, parent=session)
        context2 = AgentContext(config2, parent=session)

        # context1 添加记忆
        context1.add_memory({"role": "user", "content": "共享消息"})

        # context2 也能看到
        assert len(context2.get_memory()) == 1
        assert context2.get_memory()[0]["content"] == "共享消息"

    def test_hybrid_memory_read_write_isolation(self):
        """测试 HYBRID 模式读写隔离"""
        session = SessionContext("session123")
        session.add_memory({"role": "user", "content": "Session 消息"})

        config = AgentConfig(
            agent_type="planner",
            system_prompt="规划者",
            memory_mode=MemoryMode.HYBRID,
        )
        context = AgentContext(config, parent=session)

        # 读取包含 Session 消息
        memory = context.get_memory()
        assert len(memory) == 1

        # 写入不写入 Session
        context.add_memory({"role": "assistant", "content": "私有笔记"})
        assert len(session.get_memory()) == 1  # Session 不变

        # 但自己能看到
        memory = context.get_memory()
        assert len(memory) == 2

    def test_switch_context_preserves_isolated_memory(self):
        """测试切换上下文时隔离记忆保持"""
        agent = StatelessAgent()

        # Reviewer 有独立记忆
        reviewer_context = AgentContextFactory.create("reviewer")
        agent.switch_context(reviewer_context)
        agent.add_memory({"role": "user", "content": "审查记忆"})

        # 切换到 Developer（共享记忆）
        session = SessionContext("session123")
        dev_context = AgentContextFactory.create("developer", parent=session)
        agent.switch_context(dev_context)

        # Developer 没有审查记忆
        assert len(agent.get_memory()) == 0

        # 切回 Reviewer，记忆还在
        agent.switch_context(reviewer_context)
        assert len(agent.get_memory()) == 1
        assert agent.get_memory()[0]["content"] == "审查记忆"


class TestInheritanceChain:
    """继承链测试"""

    def test_full_inheritance_user_session_agent(self):
        """测试完整继承链 User → Session → Agent"""
        # 创建完整链
        user = UserContext("user123")
        user.set_preference("language", "en-US")

        session = SessionContext("session123", user)
        session.inject_context(
            {"date": "2026-03-28", "weekday": "星期六"},
            {"city": "北京"}
        )

        config = AgentConfig(
            agent_type="developer",
            system_prompt="开发者",
            memory_mode=MemoryMode.SHARED,
        )
        agent_context = AgentContext(config, parent=session)

        # Agent 可以访问 User 偏好
        flat = agent_context.to_flat_dict()
        assert "preferences" in flat

        # Agent 可以访问 Session 时间
        time_info = session.get_time()
        assert time_info["date"] == "2026-03-28"

    def test_agent_context_get_inherits_from_parent(self):
        """测试 AgentContext.get() 继承"""
        user = UserContext("user123")
        user.set("custom_key", "user_value")

        session = SessionContext("session123", user)
        session.set("session_key", "session_value")

        config = AgentConfig(
            agent_type="test",
            system_prompt="test",
        )
        agent_context = AgentContext(config, parent=session)

        # 可以获取 Session 的值
        assert agent_context.get("session_key") == "session_value"

        # 可以获取 User 的值
        assert agent_context.get("custom_key") == "user_value"


class TestErrorHandling:
    """错误处理测试"""

    def test_switch_context_with_invalid_type(self):
        """测试无效上下文类型"""
        agent = StatelessAgent()

        with pytest.raises(ValueError, match="必须是 AgentContext 类型"):
            agent.switch_context("not a context")

    def test_switch_context_with_empty_prompt(self):
        """测试空系统提示词"""
        config = AgentConfig(
            agent_type="test",
            system_prompt="",  # 空
        )
        agent = StatelessAgent()

        with pytest.raises(ValueError, match="必须有 system_prompt"):
            agent.switch_context(AgentContext(config))

    def test_factory_create_nonexistent_type(self):
        """测试创建不存在的类型"""
        with pytest.raises(ValueError, match="未知的 Agent 类型"):
            AgentContextFactory.create("nonexistent_agent")

    def test_get_template_nonexistent(self):
        """测试获取不存在的模板"""
        template = AgentContextFactory.get_template("nonexistent")
        assert template is None


class TestPerformanceAndResources:
    """性能和资源测试"""

    def test_large_memory_isolated_mode(self):
        """测试大量隔离记忆"""
        config = AgentConfig(
            agent_type="test",
            system_prompt="test",
            memory_mode=MemoryMode.ISOLATED,
        )
        context = AgentContext(config)

        # 添加大量记忆
        for i in range(100):
            context.add_memory({"role": "user", "content": f"消息 {i}"})

        # 验证数量
        assert len(context.get_memory()) == 100
        assert context.get_isolated_memory_count() == 100

        # 清空
        context.clear_isolated_memory()
        assert len(context.get_memory()) == 0

    def test_state_cleanup_on_context_switch(self):
        """测试上下文切换时状态清理"""
        agent = StatelessAgent()

        # 设置状态
        agent.set_state("temp_data", "should_be_cleared")

        # 切换上下文
        context = AgentContextFactory.create("developer")
        agent.switch_context(context)

        # 状态被清空
        assert agent.get_state("temp_data") is None

    def test_manager_handles_many_sessions(self):
        """测试管理器处理大量会话"""
        manager = StatelessAgentManager()

        # 创建大量会话
        for i in range(50):
            manager.switch_agent_type(f"session_{i}", "developer")

        # 验证数量
        assert len(manager.list_sessions()) == 50

        # 清理
        for session_id in manager.list_sessions():
            manager.remove(session_id)

        assert len(manager.list_sessions()) == 0


class TestRealWorldScenarios:
    """真实场景测试"""

    def test_developer_to_tester_workflow(self):
        """测试开发到测试的工作流"""
        session = SessionContext("session123")
        agent = StatelessAgent()

        # 开发阶段
        dev_context = AgentContextFactory.create("developer", parent=session)
        agent.switch_context(dev_context)
        agent.add_memory({"role": "user", "content": "写一个排序函数"})
        agent.add_memory({"role": "assistant", "content": "代码已完成"})

        # 测试阶段
        test_context = AgentContextFactory.create("tester", parent=session)
        agent.switch_context(test_context)
        agent.add_memory({"role": "user", "content": "为排序函数写测试"})

        # 共享记忆，都能看到
        assert len(session.get_memory()) == 3

    def test_reviewer_independent_analysis(self):
        """测试审查者独立分析"""
        session = SessionContext("session123")
        session.add_memory({"role": "user", "content": "开发讨论"})

        agent = StatelessAgent()

        # 审查者独立记忆
        review_context = AgentContextFactory.create("reviewer", parent=session)
        agent.switch_context(review_context)

        # 看不到开发讨论
        assert len(agent.get_memory()) == 0

        # 添加审查内容
        agent.add_memory({"role": "user", "content": "审查代码 X"})
        agent.add_memory({"role": "assistant", "content": "审查结果"})

        # 只有审查记忆
        assert len(agent.get_memory()) == 2

    def test_multiple_agents_same_session(self):
        """测试同一会话多个 Agent"""
        manager = StatelessAgentManager()
        session = SessionContext("shared_session")

        # 创建两个 Agent 处理不同任务
        agent1 = manager.switch_agent_type("session1", "developer", session)
        agent2 = manager.switch_agent_type("session2", "planner", session)

        # 不同 Agent，不同上下文
        assert agent1.agent_type == "developer"
        assert agent2.agent_type == "planner"

        # 共享 Session 记忆
        session.add_memory({"role": "user", "content": "全局消息"})

        agent1_context = AgentContextFactory.create("developer", parent=session)
        agent1.switch_context(agent1_context)
        assert len(agent1.get_memory()) == 1