"""
端到端测试 - AgentContext 完整工作流

测试目标：
1. 完整的 Session 生命周期中 Agent 切换
2. 真实场景：开发 → 测试 → 审查 → 部署
3. 记忆在多 Agent 间的正确流转
4. API 层面的上下文管理
"""

import pytest
from simple_agent.core.context_space import (
    UserContext,
    SessionContext,
    TaskContext,
    AgentContext,
    AgentConfig,
    AgentContextFactory,
    MemoryMode,
    ContextManager,
)
from simple_agent.core.stateless_agent import StatelessAgent, StatelessAgentManager


class TestEndToEndAgentSwitching:
    """端到端 Agent 切换测试"""

    def test_full_development_lifecycle(self):
        """
        完整开发生命周期：
        用户 → 创建 Session → 规划 → 开发 → 测试 → 审查 → 完成
        """
        # 1. 用户登录
        user = UserContext("user_001")
        user.set_preference("language", "zh-CN")
        user.grant_permission("developer")
        user.grant_permission("tester")
        user.grant_permission("reviewer")

        # 2. 创建 Session
        manager = ContextManager()
        session = manager.create_session_with_context(
            "session_001",
            user.user_id,
            inject_time_location=False  # 测试环境不需要真实注入
        )
        session.inject_context(
            {"date": "2026-03-28", "weekday": "星期六"},
            {"city": "北京", "country": "中国"}
        )

        # 3. 创建无状态 Agent
        agent = StatelessAgent()

        # 4. 阶段一：规划
        planner_context = AgentContextFactory.create("planner", parent=session)
        agent.switch_context(planner_context)

        agent.add_memory({"role": "user", "content": "需求：实现用户登录功能"})
        agent.add_memory({"role": "assistant", "content": "规划：1. 设计API 2. 实现逻辑 3. 添加测试"})

        # 验证规划记忆已保存
        assert len(session.get_memory()) == 2

        # 5. 阶段二：开发
        dev_context = AgentContextFactory.create("developer", parent=session)
        agent.switch_context(dev_context)

        # 开发者能看到规划内容（SHARED 模式）
        memory = agent.get_memory()
        assert len(memory) == 2
        assert "规划" in memory[1]["content"]

        agent.add_memory({"role": "user", "content": "开始实现登录API"})
        agent.add_memory({"role": "assistant", "content": "登录API已实现"})

        # 6. 阶段三：测试
        tester_context = AgentContextFactory.create("tester", parent=session)
        agent.switch_context(tester_context)

        memory = agent.get_memory()
        assert len(memory) == 4  # 规划 + 开发

        agent.add_memory({"role": "user", "content": "为登录API写测试"})
        agent.add_memory({"role": "assistant", "content": "测试用例已编写"})

        # 7. 阶段四：审查（独立记忆）
        reviewer_context = AgentContextFactory.create("reviewer", parent=session)
        agent.switch_context(reviewer_context)

        # 审查者看不到之前的对话（ISOLATED 模式）
        memory = agent.get_memory()
        assert len(memory) == 0

        agent.add_memory({"role": "user", "content": "审查登录功能代码"})
        agent.add_memory({"role": "assistant", "content": "代码审查通过"})

        # 审查记忆独立
        assert len(agent.get_memory()) == 2

        # 8. 验证 Session 记忆完整性
        session_memory = session.get_memory()
        # 规划(2) + 开发(2) + 测试(2) = 6（审查是隔离的）
        assert len(session_memory) == 6

        # 9. 验证用户统计
        user.record_session()
        assert user._data["stats"]["total_sessions"] == 1

    def test_multi_session_parallel_agents(self):
        """
        多 Session 并行执行：
        不同用户同时使用不同 Agent
        """
        manager = StatelessAgentManager()

        # 用户1：开发任务
        user1 = UserContext("user_001")
        session1 = SessionContext("session_001", user1)
        agent1 = manager.switch_agent_type("session_001", "developer", session1)
        agent1.set_state("task", "实现功能A")

        # 用户2：测试任务
        user2 = UserContext("user_002")
        session2 = SessionContext("session_002", user2)
        agent2 = manager.switch_agent_type("session_002", "tester", session2)
        agent2.set_state("task", "测试功能B")

        # 用户3：审查任务
        user3 = UserContext("user_003")
        session3 = SessionContext("session_003", user3)
        agent3 = manager.switch_agent_type("session_003", "reviewer", session3)
        agent3.set_state("task", "审查功能C")

        # 验证隔离
        assert agent1.agent_type == "developer"
        assert agent2.agent_type == "tester"
        assert agent3.agent_type == "reviewer"

        assert agent1 is not agent2
        assert agent2 is not agent3

        # 各自添加记忆
        agent1.add_memory({"role": "user", "content": "开发消息"})
        agent2.add_memory({"role": "user", "content": "测试消息"})
        agent3.add_memory({"role": "user", "content": "审查消息"})

        # Session 记忆隔离
        assert len(session1.get_memory()) == 1
        assert len(session2.get_memory()) == 1
        # reviewer 是 ISOLATED，不写入 session
        assert len(session3.get_memory()) == 0

        # 清理
        manager.remove("session_001")
        manager.remove("session_002")
        manager.remove("session_003")

        assert len(manager.list_sessions()) == 0

    def test_context_recovery_after_error(self):
        """
        错误恢复测试：
        切换失败后状态保持
        """
        agent = StatelessAgent()

        # 初始状态
        context1 = AgentContextFactory.create("developer")
        agent.switch_context(context1)

        # 尝试切换到无效上下文
        with pytest.raises(ValueError):
            agent.switch_context(None)

        # 上下文仍然有效（未被破坏）
        assert agent.agent_type == "developer"
        assert agent.has_context() is True

    def test_memory_overflow_protection(self):
        """
        记忆溢出保护：
        大量记忆时系统稳定性
        """
        session = SessionContext("session_large")
        agent = StatelessAgent()

        context = AgentContextFactory.create("developer", parent=session)
        agent.switch_context(context)

        # 添加大量记忆
        for i in range(1000):
            agent.add_memory({
                "role": "user" if i % 2 == 0 else "assistant",
                "content": f"消息 {i}: " + "x" * 100
            })

        # 系统仍然正常工作
        assert len(session.get_memory()) == 1000

        # 清空后恢复正常
        session.clear_memory()
        assert len(agent.get_memory()) == 0

    def test_user_preferences_affect_agent(self):
        """
        用户偏好影响 Agent 行为：
        语言设置传递到 Agent
        """
        user = UserContext("user_intl")
        user.set_preference("language", "en-US")
        user.set_preference("timezone", "America/New_York")

        session = SessionContext("session_intl", user)
        context = AgentContextFactory.create("developer", parent=session)

        # Agent 可以通过继承访问用户偏好
        flat = context.to_flat_dict()
        assert "preferences" in flat

        # 验证偏好正确传递
        user_prefs = user._data["preferences"]
        assert user_prefs["language"] == "en-US"


class TestAPIIntegration:
    """API 集成测试"""

    def test_context_manager_full_flow(self):
        """
        ContextManager 完整流程
        """
        manager = ContextManager()

        # 创建完整上下文链
        context = manager.build_agent_context(
            user_id="user_001",
            session_id="session_001",
            task_id="task_001"
        )

        # 验证所有层级存在
        assert "user" in context
        assert "session" in context
        assert "task" in context
        assert "flat" in context

        # 验证扁平化数据
        flat = context["flat"]
        assert "language" in flat
        assert "default_agent" in flat

    def test_session_context_injection(self):
        """
        Session 上下文注入
        """
        manager = ContextManager()

        # 创建会话（不注入时间位置，因为测试环境可能无网络）
        session = manager.create_session_with_context(
            "session_test",
            "user_test",
            inject_time_location=False
        )

        # 手动注入
        session.inject_context(
            {"date": "2026-03-28", "weekday": "星期六", "timezone": "Asia/Shanghai"},
            {"city": "上海", "country": "中国"}
        )

        # 验证注入成功
        time_info = session.get_time()
        assert time_info["date"] == "2026-03-28"

        location_info = session.get_location()
        assert location_info["city"] == "上海"

        # 生成上下文字符串
        context_str = session.to_context_string()
        assert "2026-03-28" in context_str
        assert "上海" in context_str


class TestMemoryModeScenarios:
    """记忆模式真实场景测试"""

    def test_shared_mode_collaboration(self):
        """
        SHARED 模式：团队协作
        多个开发者共享同一 Session
        """
        session = SessionContext("team_session")

        # 开发者A
        dev1 = StatelessAgent()
        dev1_context = AgentContextFactory.create("developer", parent=session)
        dev1.switch_context(dev1_context)
        dev1.add_memory({"role": "user", "content": "开发者A：我完成了模块1"})

        # 开发者B（同一 Session）
        dev2 = StatelessAgent()
        dev2_context = AgentContextFactory.create("developer", parent=session)
        dev2.switch_context(dev2_context)
        dev2.add_memory({"role": "user", "content": "开发者B：我完成了模块2"})

        # 两个开发者都能看到所有消息
        assert len(dev1.get_memory()) == 2
        assert len(dev2.get_memory()) == 2

    def test_isolated_mode_security_review(self):
        """
        ISOLATED 模式：安全审查
        审查者不应看到开发细节
        """
        session = SessionContext("security_session")

        # 开发阶段
        dev_context = AgentContextFactory.create("developer", parent=session)
        agent = StatelessAgent()
        agent.switch_context(dev_context)
        agent.add_memory({"role": "user", "content": "敏感信息：密码是123456"})

        # 安全审查（独立记忆）
        reviewer_context = AgentContextFactory.create("reviewer", parent=session)
        agent.switch_context(reviewer_context)

        # 审查者看不到敏感信息
        assert len(agent.get_memory()) == 0

        # 审查者添加自己的记录
        agent.add_memory({"role": "assistant", "content": "安全审查报告"})

        # Session 不包含审查记忆
        assert "安全审查报告" not in str(session.get_memory())

    def test_hybrid_mode_planner(self):
        """
        HYBRID 模式：规划者
        可以读取团队讨论，但笔记私有
        """
        session = SessionContext("planning_session")
        session.add_memory({"role": "user", "content": "团队讨论：功能需求"})

        # 规划者（HYBRID 模式）
        planner_config = AgentConfig(
            agent_type="planner",
            system_prompt="规划者",
            memory_mode=MemoryMode.HYBRID,
        )
        planner_context = AgentContext(planner_config, parent=session)
        agent = StatelessAgent()
        agent.switch_context(planner_context)

        # 能看到团队讨论
        memory = agent.get_memory()
        assert len(memory) == 1
        assert "团队讨论" in memory[0]["content"]

        # 添加私有笔记
        agent.add_memory({"role": "assistant", "content": "私有规划笔记"})

        # 笔记不写入 Session
        assert len(session.get_memory()) == 1

        # 自己能看到笔记
        memory = agent.get_memory()
        assert len(memory) == 2


class TestPerformanceScenarios:
    """性能场景测试"""

    def test_rapid_context_switching(self):
        """
        快速上下文切换
        """
        agent = StatelessAgent()
        session = SessionContext("perf_session")

        # 快速切换 100 次
        for i in range(100):
            agent_type = ["developer", "tester", "reviewer"][i % 3]
            context = AgentContextFactory.create(agent_type, parent=session)
            agent.switch_context(context)

        # 最后一次 (i=99): 99 % 3 = 0 -> developer
        assert agent.agent_type == "developer"

    def test_large_session_count(self):
        """
        大量 Session 管理
        """
        manager = StatelessAgentManager()

        # 创建 100 个 Session
        for i in range(100):
            manager.switch_agent_type(f"session_{i}", "developer")

        # 验证数量
        assert len(manager.list_sessions()) == 100

        # 清理所有
        for session_id in manager.list_sessions():
            manager.remove(session_id)

        assert len(manager.list_sessions()) == 0

    def test_deep_inheritance_chain(self):
        """
        深层继承链访问性能
        """
        # 创建深层链
        user = UserContext("deep_user")
        user.set("custom_key", "value1")  # 使用 set 而不是 set_preference

        session = SessionContext("deep_session", user)
        session.set("level2", "value2")

        task = TaskContext("deep_task", session)
        task.set("level3", "value3")

        agent_config = AgentConfig(
            agent_type="test",
            system_prompt="test",
        )
        agent_context = AgentContext(agent_config, task)
        agent_context.set("level4", "value4")

        # 快速访问深层值
        for _ in range(100):
            value = agent_context.get("custom_key")
            assert value == "value1"