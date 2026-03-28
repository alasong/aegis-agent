"""
测试多上下文空间
"""

import pytest
import time
from simple_agent.core.context_space import (
    ContextSpace,
    ContextLevel,
    UserContext,
    SessionContext,
    TaskContext,
    ContextCache,
    ContextManager,
)


class TestContextSpace:
    """测试 ContextSpace 基类"""

    def test_context_space_create(self):
        """测试创建上下文空间"""
        context = ContextSpace(ContextLevel.USER)
        assert context.level == ContextLevel.USER
        assert context._data == {}
        assert "created_at" in context._metadata

    def test_context_space_set_get(self):
        """测试设置和获取值"""
        context = ContextSpace(ContextLevel.USER)
        context.set("key1", "value1")
        context.set("key2", {"nested": "value"})

        assert context.get("key1") == "value1"
        assert context.get("key2") == {"nested": "value"}
        assert context.get("not_exist") is None
        assert context.get("not_exist", "default") == "default"

    def test_context_space_delete(self):
        """测试删除值"""
        context = ContextSpace(ContextLevel.USER)
        context.set("key1", "value1")
        assert context.delete("key1") is True
        assert context.get("key1") is None
        assert context.delete("not_exist") is False

    def test_context_space_inherit(self):
        """测试继承"""
        parent = ContextSpace(ContextLevel.USER)
        parent.set("parent_key", "parent_value")
        parent.set("shared_key", "parent")

        child = ContextSpace(ContextLevel.SESSION, parent=parent)
        child.set("child_key", "child_value")
        child.set("shared_key", "child")

        # 子级可以访问父级的值
        assert child.get("parent_key") == "parent_value"
        assert child.get("child_key") == "child_value"

        # 子级覆盖父级
        assert child.get("shared_key") == "child"

        # 父级不受影响
        assert parent.get("shared_key") == "parent"

    def test_context_space_merge(self):
        """测试合并"""
        parent = ContextSpace(ContextLevel.USER)
        parent.set("key1", "parent")

        context1 = ContextSpace(ContextLevel.SESSION, parent=parent)
        context1.set("key1", "child1")
        context1.set("key2", "child1_only")

        context2 = ContextSpace(ContextLevel.SESSION, parent=parent)
        context2.set("key1", "child2")
        context2.set("key3", "child2_only")

        merged = context1.merge(context2)

        # 合并后包含所有值
        assert merged.get("key1") == "child1"  # context1 优先
        assert merged.get("key2") == "child1_only"
        assert merged.get("key3") == "child2_only"

    def test_context_space_to_dict(self):
        """测试序列化"""
        context = ContextSpace(ContextLevel.USER)
        context.set("key1", "value1")

        data = context.to_dict()
        assert data["level"] == "user"
        assert data["data"]["key1"] == "value1"
        assert "metadata" in data

    def test_context_space_from_dict(self):
        """测试反序列化"""
        data = {
            "level": "user",
            "data": {"key1": "value1"},
            "metadata": {"created_at": "2026-01-01T00:00:00"},
        }

        context = ContextSpace.from_dict(data)
        assert context.level == ContextLevel.USER
        assert context.get("key1") == "value1"

    def test_context_space_to_flat_dict(self):
        """测试扁平化"""
        parent = ContextSpace(ContextLevel.USER)
        parent.set("parent_key", "parent_value")

        child = ContextSpace(ContextLevel.SESSION, parent=parent)
        child.set("child_key", "child_value")

        flat = child.to_flat_dict()
        assert "parent_key" in flat
        assert "child_key" in flat
        assert flat["parent_key"] == "parent_value"
        assert flat["child_key"] == "child_value"


class TestUserContext:
    """测试用户上下文"""

    def test_user_context_create(self):
        """测试创建用户上下文"""
        user = UserContext("user123")
        assert user.user_id == "user123"
        assert user.level == ContextLevel.USER
        assert "preferences" in user._data
        assert "permissions" in user._data

    def test_user_context_preferences(self):
        """测试用户偏好"""
        user = UserContext("user123")

        # 获取偏好
        assert user.get_preference("language") == "zh-CN"
        assert user.get_preference("timezone") == "Asia/Shanghai"

        # 设置偏好
        user.set_preference("language", "en-US")
        assert user.get_preference("language") == "en-US"

    def test_user_context_permissions(self):
        """测试用户权限"""
        user = UserContext("user123")

        # 默认权限
        assert user.has_permission("cli") is True
        assert user.has_permission("developer") is True
        assert user.has_permission("unknown_agent") is False

        # 授予权限
        user.grant_permission("custom_agent")
        assert user.has_permission("custom_agent") is True

        # 撤销权限
        user.revoke_permission("custom_agent")
        assert user.has_permission("custom_agent") is False

    def test_user_context_wildcard_permission(self):
        """测试通配符权限"""
        user = UserContext("user123")
        user._data["permissions"]["agents"] = ["*"]

        # 通配符匹配所有权限
        assert user.has_permission("any_agent") is True
        assert user.has_permission("another_agent") is True

    def test_user_context_record_session(self):
        """测试记录会话"""
        user = UserContext("user123")
        initial_count = user._data["stats"]["total_sessions"]

        user.record_session()
        assert user._data["stats"]["total_sessions"] == initial_count + 1


class TestSessionContext:
    """测试会话上下文"""

    def test_session_context_create(self):
        """测试创建会话上下文"""
        session = SessionContext("session123")
        assert session.session_id == "session123"
        assert session.level == ContextLevel.SESSION
        assert "time" in session._data
        assert "location" in session._data

    def test_session_context_with_user(self):
        """测试会话关联用户"""
        user = UserContext("user123")
        session = SessionContext("session123", user)

        assert session.parent == user
        assert session.user_id == "user123"

        # 可以访问用户偏好
        assert session.get("preferences") is not None

    def test_session_context_inject(self):
        """测试注入上下文"""
        session = SessionContext("session123")

        time_info = {"date": "2026-03-28", "weekday": "星期六"}
        location_info = {"city": "北京", "country": "中国"}

        session.inject_context(time_info, location_info)

        assert session.get_time()["date"] == "2026-03-28"
        assert session.get_location()["city"] == "北京"

    def test_session_context_memory(self):
        """测试对话记忆"""
        session = SessionContext("session123")

        session.add_memory({"role": "user", "content": "你好"})
        session.add_memory({"role": "assistant", "content": "你好！"})

        memory = session.get_memory()
        assert len(memory) == 2
        assert memory[0]["role"] == "user"

        session.clear_memory()
        assert len(session.get_memory()) == 0

    def test_session_context_to_context_string(self):
        """测试上下文字符串"""
        session = SessionContext("session123")
        session.inject_context(
            {"date": "2026-03-28", "weekday": "星期六"},
            {"city": "北京", "country": "中国"}
        )

        context_str = session.to_context_string()
        assert "2026-03-28" in context_str
        assert "星期六" in context_str
        assert "北京" in context_str


class TestTaskContext:
    """测试任务上下文"""

    def test_task_context_create(self):
        """测试创建任务上下文"""
        task = TaskContext("task123")
        assert task.task_id == "task123"
        assert task.level == ContextLevel.TASK
        assert task._data["status"] == "pending"

    def test_task_context_with_session(self):
        """测试任务关联会话"""
        user = UserContext("user123")
        session = SessionContext("session123", user)
        task = TaskContext("task123", session)

        assert task.parent == session
        assert task.session_id == "session123"
        assert task.user_id == "user123"

    def test_task_context_status(self):
        """测试任务状态"""
        task = TaskContext("task123")

        task.start()
        assert task._data["status"] == "running"
        assert "started_at" in task._data

        task.complete()
        assert task._data["status"] == "completed"
        assert "completed_at" in task._data

    def test_task_context_fail(self):
        """测试任务失败"""
        task = TaskContext("task123")
        task.start()
        task.fail("Something went wrong")

        assert task._data["status"] == "failed"
        assert len(task._data["errors"]) == 1
        assert task._data["errors"][0]["error"] == "Something went wrong"

    def test_task_context_iteration(self):
        """测试迭代次数"""
        task = TaskContext("task123")
        task._data["max_iterations"] = 3

        assert task.is_max_iterations() is False

        task.increment_iteration()
        task.increment_iteration()
        task.increment_iteration()

        assert task._data["iteration"] == 3
        assert task.is_max_iterations() is True

    def test_task_context_tool_calls(self):
        """测试工具调用记录"""
        task = TaskContext("task123")

        task.add_tool_call("WebSearchTool", {"query": "test"}, "result", success=True)
        task.add_tool_call("BashTool", {"cmd": "ls"}, "error", success=False)

        calls = task._data["tool_calls"]
        assert len(calls) == 2
        assert calls[0]["tool"] == "WebSearchTool"
        assert calls[0]["success"] is True
        assert calls[1]["success"] is False

    def test_task_context_files(self):
        """测试文件记录"""
        task = TaskContext("task123")

        task.add_file("/path/to/file1.py")
        task.add_file("/path/to/file2.py")
        task.add_file("/path/to/file1.py")  # 重复不会添加

        assert len(task._data["files"]) == 2

    def test_task_context_intermediate(self):
        """测试中间结果"""
        task = TaskContext("task123")

        task.set_intermediate("step1", {"status": "done"})
        task.set_intermediate("step2", {"data": [1, 2, 3]})

        assert task.get_intermediate("step1") == {"status": "done"}
        assert task.get_intermediate("step2") == {"data": [1, 2, 3]}
        assert task.get_intermediate("not_exist") is None
        assert task.get_intermediate("not_exist", "default") == "default"


class TestContextCache:
    """测试上下文缓存"""

    def test_cache_set_get(self):
        """测试缓存设置和获取"""
        cache = ContextCache(max_size=10)

        user = UserContext("user123")
        cache.set(user)

        retrieved = cache.get(ContextLevel.USER, "user123")
        assert retrieved is not None
        assert retrieved.user_id == "user123"

    def test_cache_miss(self):
        """测试缓存未命中"""
        cache = ContextCache()
        result = cache.get(ContextLevel.USER, "not_exist")
        assert result is None

    def test_cache_lru_eviction(self):
        """测试 LRU 淘汰"""
        cache = ContextCache(max_size=3)

        # 添加 3 个
        for i in range(3):
            user = UserContext(f"user{i}")
            cache.set(user)

        # 添加第 4 个，应该淘汰第一个
        user4 = UserContext("user4")
        cache.set(user4)

        # 第一个应该被淘汰
        assert cache.get(ContextLevel.USER, "user0") is None
        assert cache.get(ContextLevel.USER, "user4") is not None

    def test_cache_delete(self):
        """测试缓存删除"""
        cache = ContextCache()

        user = UserContext("user123")
        cache.set(user)

        cache.delete(ContextLevel.USER, "user123")

        assert cache.get(ContextLevel.USER, "user123") is None


class TestContextManager:
    """测试上下文管理器"""

    def test_manager_get_user_context(self):
        """测试获取用户上下文"""
        manager = ContextManager()

        user = manager.get_user_context("user123")
        assert user is not None
        assert user.user_id == "user123"

        # 再次获取应该是同一个实例
        user2 = manager.get_user_context("user123")
        assert user is user2

    def test_manager_get_session_context(self):
        """测试获取会话上下文"""
        manager = ContextManager()

        session = manager.get_session_context("session123", "user123")
        assert session is not None
        assert session.session_id == "session123"
        assert session.user_id == "user123"

    def test_manager_get_task_context(self):
        """测试获取任务上下文"""
        manager = ContextManager()

        task = manager.get_task_context("task123", "session123", "user123")
        assert task is not None
        assert task.task_id == "task123"
        assert task.session_id == "session123"
        assert task.user_id == "user123"

    def test_manager_build_agent_context(self):
        """测试构建 Agent 上下文"""
        manager = ContextManager()

        # 先创建会话并注入上下文
        session = manager.get_session_context("session123", "user123")
        session.inject_context(
            {"date": "2026-03-28", "weekday": "星期六"},
            {"city": "北京"}
        )

        # 构建完整上下文
        context = manager.build_agent_context(
            user_id="user123",
            session_id="session123",
            task_id="task123"
        )

        assert "user" in context
        assert "session" in context
        assert "task" in context
        assert "flat" in context

        # 验证扁平化字段
        flat = context["flat"]
        assert flat.get("date") == "2026-03-28"
        assert flat.get("location") == "北京"
        assert flat.get("language") == "zh-CN"

    def test_manager_create_session_with_context(self):
        """测试创建会话并注入上下文"""
        manager = ContextManager()

        session = manager.create_session_with_context(
            "session123",
            "user123",
            inject_time_location=True
        )

        # 应该有时间信息（由 GetContextTool 注入）
        # 注意：这可能失败如果网络不可用
        # 所以只检查方法不抛出异常
        assert session is not None


class TestInheritance:
    """测试继承关系"""

    def test_full_inheritance_chain(self):
        """测试完整继承链"""
        # 创建用户上下文
        user = UserContext("user123")
        user.set_preference("language", "en-US")
        user.grant_permission("developer")

        # 创建会话上下文
        session = SessionContext("session123", user)
        session.inject_context(
            {"date": "2026-03-28", "weekday": "星期六"},
            {"city": "北京"}
        )

        # 创建任务上下文
        task = TaskContext("task123", session)
        task.set_intermediate("step", "processing")

        # 任务可以访问所有层级的数据
        assert task.get("preferences") is not None  # 用户偏好
        assert task.get("location") is not None     # 会话位置
        assert task.get_intermediate("step") == "processing"  # 任务数据

        # 检查权限
        assert task.parent.parent.has_permission("developer") is True


class TestSerialization:
    """测试序列化"""

    def test_user_context_serialization(self):
        """测试用户上下文序列化"""
        user = UserContext("user123")
        user.set_preference("language", "en-US")

        data = user.to_dict()
        restored = UserContext.from_dict(data)

        assert restored.user_id == "user123"
        assert restored.get_preference("language") == "en-US"

    def test_session_context_serialization(self):
        """测试会话上下文序列化"""
        session = SessionContext("session123")
        session.inject_context(
            {"date": "2026-03-28", "weekday": "星期六"},
            {"city": "北京"}
        )
        session.add_memory({"role": "user", "content": "test"})

        data = session.to_dict()
        restored = SessionContext.from_dict(data)

        assert restored.session_id == "session123"
        assert restored.get_time()["date"] == "2026-03-28"
        assert len(restored.get_memory()) == 1

    def test_task_context_serialization(self):
        """测试任务上下文序列化"""
        task = TaskContext("task123")
        task.start()
        task.add_tool_call("TestTool", {}, "result")

        data = task.to_dict()
        restored = TaskContext.from_dict(data)

        assert restored.task_id == "task123"
        assert restored._data["status"] == "running"
        assert len(restored._data["tool_calls"]) == 1