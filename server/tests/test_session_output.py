"""
Tests for session_output module

简化后的测试:
- 临时会话 vs 持久化会话
- 会话创建、切换、删除
- 任务输出保存
- 会话升级
- 别名设置
"""

import pytest
import os
import json
import tempfile
import shutil
import sys
from datetime import datetime

# 添加当前目录到路径（simple_agent 在 server/ 目录下）
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from simple_agent.services.session_output import (
    SessionType,
    Session,
    TaskOutput,
    SessionOutputManager,
    get_session_output_manager,
    reset_manager,
    generate_short_id,
    generate_friendly_name,
)


class TestHelpers:
    """测试辅助函数"""

    def test_generate_short_id(self):
        """测试短ID生成"""
        id1 = generate_short_id()
        id2 = generate_short_id()

        assert len(id1) == 6
        assert len(id2) == 6
        assert id1 != id2  # 应该不同

    def test_generate_friendly_name_with_english(self):
        """测试英文任务命名"""
        name = generate_friendly_name("analyze the project structure")
        assert "analyze" in name or "project" in name

    def test_generate_friendly_name_with_chinese(self):
        """测试中文任务命名"""
        name = generate_friendly_name("分析项目结构")
        assert "分析" in name or "项目" in name

    def test_generate_friendly_name_empty(self):
        """测试空输入命名"""
        name = generate_friendly_name(None)
        assert "session_" in name


class TestTaskOutput:
    """测试 TaskOutput"""

    def test_create_task_output(self):
        """测试创建任务输出"""
        task = TaskOutput(
            task_id="task_001",
            input="分析项目",
            result="分析完成",
            files=["file1.py", "file2.py"],
        )

        assert task.task_id == "task_001"
        assert task.input == "分析项目"
        assert task.result == "分析完成"
        assert len(task.files) == 2
        assert task.created_at is not None

    def test_task_output_to_dict(self):
        """测试序列化"""
        task = TaskOutput(
            task_id="task_001",
            input="test",
            result="done",
        )

        data = task.to_dict()

        assert data["task_id"] == "task_001"
        assert data["input"] == "test"
        assert data["result"] == "done"

    def test_task_output_from_dict(self):
        """测试反序列化"""
        data = {
            "task_id": "task_002",
            "input": "test input",
            "result": "test result",
            "files": ["a.txt"],
            "created_at": "2026-01-01T00:00:00",
            "metadata": {"key": "value"},
        }

        task = TaskOutput.from_dict(data)

        assert task.task_id == "task_002"
        assert task.files == ["a.txt"]
        assert task.metadata == {"key": "value"}


class TestSession:
    """测试 Session"""

    def test_create_temporary_session(self):
        """测试创建临时会话"""
        session = Session(
            session_id="t_abc123",
            session_type=SessionType.TEMPORARY,
            name="test_session",
        )

        assert session.session_id == "t_abc123"
        assert session.is_temporary()
        assert not session.is_persistent()

    def test_create_persistent_session(self):
        """测试创建持久化会话"""
        session = Session(
            session_id="s_xyz789",
            session_type=SessionType.PERSISTENT,
            name="my_project",
        )

        assert session.session_id == "s_xyz789"
        assert session.is_persistent()
        assert not session.is_temporary()

    def test_session_display_name(self):
        """测试显示名称优先级"""
        session = Session(
            session_id="s_123",
            session_type=SessionType.PERSISTENT,
            name="project_name",
            alias="my_alias",
        )

        # 别名优先
        assert session.get_display_name() == "my_alias"

        # 没有别名用名称
        session.alias = None
        assert session.get_display_name() == "project_name"

        # 都没有用ID
        session.name = ""
        assert session.get_display_name() == "s_123"

    def test_session_with_tasks(self):
        """测试会话包含任务"""
        session = Session(
            session_id="t_001",
            session_type=SessionType.TEMPORARY,
        )

        task = TaskOutput(task_id="t1", input="test", result="done")
        session.tasks[task.task_id] = task

        assert len(session.tasks) == 1
        assert "t1" in session.tasks


class TestSessionOutputManager:
    """测试 SessionOutputManager"""

    @pytest.fixture
    def temp_output_dir(self):
        """创建临时输出目录"""
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        shutil.rmtree(temp_dir, ignore_errors=True)

    @pytest.fixture
    def manager(self, temp_output_dir):
        """创建管理器"""
        reset_manager()
        return SessionOutputManager(temp_output_dir)

    def test_create_temporary_session(self, manager):
        """测试创建临时会话"""
        session = manager.create_session(SessionType.TEMPORARY)

        assert session is not None
        assert session.is_temporary()
        assert session.session_id.startswith("t_")
        assert session.name  # 应该有自动生成的名称

    def test_create_persistent_session(self, manager, temp_output_dir):
        """测试创建持久化会话"""
        session = manager.create_session(SessionType.PERSISTENT, name="my_project")

        assert session is not None
        assert session.is_persistent()
        assert session.name == "my_project"

        # 检查目录已创建
        session_dir = os.path.join(temp_output_dir, "sessions", session.session_id)
        assert os.path.exists(session_dir)

    def test_create_session_with_custom_id(self, manager):
        """测试自定义会话ID"""
        session = manager.create_session(
            SessionType.PERSISTENT,
            session_id="custom_001",
            name="custom"
        )

        assert session.session_id == "custom_001"

    def test_get_session(self, manager):
        """测试获取会话"""
        created = manager.create_session(SessionType.TEMPORARY, name="test_session")

        # 通过ID获取
        session = manager.get_session(created.session_id)
        assert session is not None

    def test_get_nonexistent_session(self, manager):
        """测试获取不存在的会话"""
        session = manager.get_session("nonexistent")
        assert session is None

    def test_switch_session(self, manager):
        """测试切换会话"""
        s1 = manager.create_session(SessionType.TEMPORARY, name="s1")
        s2 = manager.create_session(SessionType.TEMPORARY, name="s2")

        result = manager.switch_session(s1.session_id)

        assert result is True
        assert manager.get_current_session().session_id == s1.session_id

    def test_save_output_temporary(self, manager):
        """测试临时会话保存输出"""
        manager.create_session(SessionType.TEMPORARY)

        output_path = manager.save_output(
            task_id="task_001",
            input_text="test input",
            result="test result",
        )

        # 临时会话不写入磁盘
        assert output_path == ""

        # 但保存在内存中
        session = manager.get_current_session()
        assert "task_001" in session.tasks

    def test_save_output_persistent(self, manager, temp_output_dir):
        """测试持久化会话保存输出"""
        session = manager.create_session(SessionType.PERSISTENT, name="persistent_session")

        output_path = manager.save_output(
            task_id="task_001",
            input_text="test input",
            result="test result",
            files=["file1.py"],
        )

        # 持久化会话写入磁盘
        assert output_path != ""
        assert os.path.exists(output_path)

    def test_get_outputs(self, manager):
        """测试获取会话输出"""
        manager.create_session(SessionType.TEMPORARY)

        manager.save_output("t1", "input1", "result1")
        manager.save_output("t2", "input2", "result2")

        outputs = manager.get_outputs()

        assert len(outputs) == 2

    def test_save_memory(self, manager, temp_output_dir):
        """测试保存记忆"""
        manager.create_session(SessionType.PERSISTENT, name="memory_session")

        messages = [
            {"role": "user", "content": "hello"},
            {"role": "assistant", "content": "hi there"},
        ]

        result = manager.save_memory(messages)
        assert result is True

        # 检查文件
        session = manager.get_current_session()
        memory_file = os.path.join(
            temp_output_dir, "sessions", session.session_id, "memory.json"
        )
        assert os.path.exists(memory_file)

    def test_delete_session(self, manager, temp_output_dir):
        """测试删除会话"""
        session = manager.create_session(SessionType.PERSISTENT, name="to_delete")
        manager.save_output("t1", "test", "result")

        result = manager.delete_session(session.session_id)

        assert result is True

        # 检查目录已删除
        session_dir = os.path.join(temp_output_dir, "sessions", session.session_id)
        assert not os.path.exists(session_dir)

    def test_promote_to_persistent(self, manager, temp_output_dir):
        """测试临时会话升级为持久化"""
        temp_session = manager.create_session(SessionType.TEMPORARY)
        temp_id = temp_session.session_id

        manager.save_output("t1", "input", "result")

        # 升级
        result = manager.promote_to_persistent(temp_id)

        assert result is True

        # 检查新会话是持久化的
        new_session = manager.get_current_session()
        assert new_session.is_persistent()
        assert new_session.session_id.startswith("s_")

        # 检查任务保留
        assert "t1" in new_session.tasks

    def test_set_alias(self, manager):
        """测试设置别名"""
        session = manager.create_session(SessionType.TEMPORARY, name="test")

        result = manager.set_alias(session.session_id, "my_alias")
        assert result is True

        # 通过别名获取
        found = manager.get_session("my_alias")
        assert found is not None
        assert found.session_id == session.session_id

    def test_list_sessions(self, manager):
        """测试列出会话"""
        manager.create_session(SessionType.TEMPORARY)
        manager.create_session(SessionType.PERSISTENT, name="p1")
        manager.create_session(SessionType.PERSISTENT, name="p2")

        all_sessions = manager.list_sessions()
        assert len(all_sessions) >= 3

        # 过滤持久化
        persistent = manager.list_sessions(SessionType.PERSISTENT)
        assert len(persistent) >= 2

    def test_load_session_from_disk(self, temp_output_dir):
        """测试从磁盘加载会话"""
        # 先创建并保存
        manager1 = SessionOutputManager(temp_output_dir)
        manager1.create_session(SessionType.PERSISTENT, name="disk_session")
        manager1.save_output("t1", "input", "result")

        # 新管理器加载
        manager2 = SessionOutputManager(temp_output_dir)
        sessions = manager2.list_sessions()

        # 应该能找到持久化会话
        assert any(s["name"] == "disk_session" for s in sessions)


class TestGlobalManager:
    """测试全局管理器"""

    def test_get_global_manager(self):
        """测试获取全局管理器"""
        reset_manager()

        manager1 = get_session_output_manager()
        manager2 = get_session_output_manager()

        assert manager1 is manager2

    def test_reset_manager(self):
        """测试重置管理器"""
        manager1 = get_session_output_manager()
        reset_manager()
        manager2 = get_session_output_manager()

        assert manager1 is not manager2


class TestIntegration:
    """集成测试"""

    @pytest.fixture
    def temp_output_dir(self):
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        shutil.rmtree(temp_dir, ignore_errors=True)

    def test_full_workflow(self, temp_output_dir):
        """测试完整工作流"""
        manager = SessionOutputManager(temp_output_dir)

        # 1. 创建临时会话
        temp_session = manager.create_session(SessionType.TEMPORARY)

        # 2. 执行任务
        manager.save_output("t1", "分析代码", "分析结果")

        # 3. 升级为持久化
        manager.promote_to_persistent()

        # 4. 继续执行任务
        manager.save_output("t2", "继续分析", "更多结果")

        # 5. 保存记忆
        manager.save_memory([{"role": "user", "content": "test"}])

        # 6. 验证
        session = manager.get_current_session()
        assert session is not None
        assert session.is_persistent()
        assert len(session.tasks) == 2