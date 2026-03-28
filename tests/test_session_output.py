"""
Tests for session_output module

测试覆盖:
- 临时会话 vs 持久化会话
- 会话创建、切换、关闭、删除
- 任务输出保存
- 会话继续交互
- 临时会话升级为持久化
"""

import pytest
import os
import json
import tempfile
import shutil
from datetime import datetime

from simple_agent.core.session_output import (
    SessionType,
    Session,
    TaskOutput,
    SessionOutputManager,
    get_session_output_manager,
    reset_manager,
)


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
            session_id="temp_001",
            session_type=SessionType.TEMPORARY,
        )

        assert session.session_id == "temp_001"
        assert session.is_temporary()
        assert not session.is_persistent()

    def test_create_persistent_session(self):
        """测试创建持久化会话"""
        session = Session(
            session_id="session_001",
            session_type=SessionType.PERSISTENT,
        )

        assert session.session_id == "session_001"
        assert session.is_persistent()
        assert not session.is_temporary()

    def test_session_with_tasks(self):
        """测试会话包含任务"""
        session = Session(
            session_id="session_001",
            session_type=SessionType.TEMPORARY,
        )

        task = TaskOutput(task_id="t1", input="test", result="done")
        session.tasks[task.task_id] = task

        assert len(session.tasks) == 1
        assert "t1" in session.tasks

    def test_session_to_dict(self):
        """测试会话序列化"""
        session = Session(
            session_id="s1",
            session_type=SessionType.PERSISTENT,
            metadata={"description": "test session"},
        )

        data = session.to_dict()

        assert data["session_id"] == "s1"
        assert data["session_type"] == "persistent"
        assert data["metadata"]["description"] == "test session"

    def test_session_from_dict(self):
        """测试会话反序列化"""
        data = {
            "session_id": "s2",
            "session_type": "temporary",
            "created_at": "2026-01-01T00:00:00",
            "updated_at": "2026-01-01T00:00:00",
            "memory": None,
            "tasks": {
                "t1": {
                    "task_id": "t1",
                    "input": "test",
                    "result": "done",
                    "files": [],
                    "created_at": "2026-01-01T00:00:00",
                    "metadata": {},
                }
            },
            "metadata": {},
        }

        session = Session.from_dict(data)

        assert session.session_id == "s2"
        assert session.is_temporary()
        assert len(session.tasks) == 1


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
        assert session.session_id.startswith("temp_")

    def test_create_persistent_session(self, manager, temp_output_dir):
        """测试创建持久化会话"""
        session = manager.create_session(SessionType.PERSISTENT, "my_session")

        assert session is not None
        assert session.is_persistent()
        assert session.session_id == "my_session"

        # 检查目录已创建
        session_dir = os.path.join(temp_output_dir, "sessions", "my_session")
        assert os.path.exists(session_dir)

        # 检查元数据文件已创建
        meta_file = os.path.join(session_dir, "session.json")
        assert os.path.exists(meta_file)

    def test_create_session_with_custom_id(self, manager):
        """测试自定义会话ID"""
        session = manager.create_session(
            SessionType.PERSISTENT,
            session_id="custom_001"
        )

        assert session.session_id == "custom_001"

    def test_get_session(self, manager):
        """测试获取会话"""
        created = manager.create_session(SessionType.TEMPORARY, "test_session")

        session = manager.get_session("test_session")

        assert session is not None
        assert session.session_id == "test_session"

    def test_get_nonexistent_session(self, manager):
        """测试获取不存在的会话"""
        session = manager.get_session("nonexistent")

        assert session is None

    def test_switch_session(self, manager):
        """测试切换会话"""
        manager.create_session(SessionType.TEMPORARY, "s1")
        manager.create_session(SessionType.TEMPORARY, "s2")

        result = manager.switch_session("s1")

        assert result is True
        assert manager.get_current_session().session_id == "s1"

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
        manager.create_session(SessionType.PERSISTENT, "persistent_session")

        output_path = manager.save_output(
            task_id="task_001",
            input_text="test input",
            result="test result",
            files=["file1.py"],
        )

        # 持久化会话写入磁盘
        assert output_path != ""
        assert os.path.exists(output_path)

        # 检查文件内容
        result_file = os.path.join(output_path, "result.txt")
        assert os.path.exists(result_file)

        with open(result_file, "r", encoding="utf-8") as f:
            content = f.read()
            assert "test input" in content
            assert "test result" in content

    def test_get_outputs(self, manager):
        """测试获取会话输出"""
        manager.create_session(SessionType.TEMPORARY)

        manager.save_output("t1", "input1", "result1")
        manager.save_output("t2", "input2", "result2")

        outputs = manager.get_outputs()

        assert len(outputs) == 2

    def test_save_and_load_memory(self, manager, temp_output_dir):
        """测试保存和加载记忆"""
        manager.create_session(SessionType.PERSISTENT, "memory_session")

        messages = [
            {"role": "user", "content": "hello"},
            {"role": "assistant", "content": "hi there"},
        ]

        result = manager.save_memory(messages)
        assert result is True

        # 检查文件
        memory_file = os.path.join(
            temp_output_dir, "sessions", "memory_session", "memory.json"
        )
        assert os.path.exists(memory_file)

    def test_close_session(self, manager):
        """测试关闭会话"""
        manager.create_session(SessionType.TEMPORARY, "to_close")

        result = manager.close_session("to_close")

        assert result is True
        assert manager.get_session("to_close") is None

    def test_delete_persistent_session(self, manager, temp_output_dir):
        """测试删除持久化会话"""
        manager.create_session(SessionType.PERSISTENT, "to_delete")
        manager.save_output("t1", "test", "result")

        result = manager.delete_session("to_delete")

        assert result is True

        # 检查目录已删除
        session_dir = os.path.join(temp_output_dir, "sessions", "to_delete")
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
        assert new_session.session_id != temp_id

        # 检查任务保留
        assert "t1" in new_session.tasks

    def test_list_sessions(self, manager):
        """测试列出会话"""
        manager.create_session(SessionType.TEMPORARY)
        manager.create_session(SessionType.PERSISTENT, "p1")
        manager.create_session(SessionType.PERSISTENT, "p2")

        all_sessions = manager.list_sessions()
        assert len(all_sessions) >= 3

        # 过滤持久化
        persistent = manager.list_sessions(SessionType.PERSISTENT)
        assert len(persistent) >= 2

    def test_load_session_from_disk(self, temp_output_dir):
        """测试从磁盘加载会话"""
        # 先创建并保存
        manager1 = SessionOutputManager(temp_output_dir)
        manager1.create_session(SessionType.PERSISTENT, "disk_session")
        manager1.save_output("t1", "input", "result")

        # 新管理器加载
        manager2 = SessionOutputManager(temp_output_dir)
        session = manager2.get_session("disk_session")

        assert session is not None
        assert session.session_id == "disk_session"
        assert "t1" in session.tasks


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

        # 6. 关闭会话
        session = manager.get_current_session()
        manager.close_session()

        # 7. 重新加载
        reloaded = manager.get_session(session.session_id)
        assert reloaded is not None
        assert len(reloaded.tasks) == 2