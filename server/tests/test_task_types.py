"""
Tests for unified task types module
"""

import pytest
import time
from simple_agent.core.task_types import (
    Task,
    TaskStatus,
    TaskPriority,
    TaskNode,
    TaskStatusEnum,
    create_task,
    generate_task_id,
)


class TestTaskStatus:
    """Test TaskStatus enum"""

    def test_status_values(self):
        """Test status enum values"""
        assert TaskStatus.PENDING == "pending"
        assert TaskStatus.RUNNING == "running"
        assert TaskStatus.COMPLETED == "completed"
        assert TaskStatus.FAILED == "failed"
        assert TaskStatus.CANCELLED == "cancelled"
        assert TaskStatus.BLOCKED == "blocked"

    def test_string_comparison(self):
        """Test that status can be compared with strings"""
        assert TaskStatus.PENDING == "pending"
        assert TaskStatus.RUNNING != "pending"
        assert TaskStatus.COMPLETED == "completed"

    def test_json_serializable(self):
        """Test that status is JSON serializable"""
        import json
        status = TaskStatus.RUNNING
        serialized = json.dumps({"status": status.value})
        deserialized = json.loads(serialized)
        assert deserialized["status"] == "running"


class TestTaskPriority:
    """Test TaskPriority enum"""

    def test_priority_values(self):
        """Test priority enum values"""
        assert TaskPriority.LOW == 1
        assert TaskPriority.NORMAL == 3
        assert TaskPriority.HIGH == 5
        assert TaskPriority.CRITICAL == 10

    def test_priority_ordering(self):
        """Test priority ordering"""
        assert TaskPriority.LOW < TaskPriority.NORMAL
        assert TaskPriority.NORMAL < TaskPriority.HIGH
        assert TaskPriority.HIGH < TaskPriority.CRITICAL


class TestTask:
    """Test Task dataclass"""

    def test_create_task(self):
        """Test creating a task"""
        task = Task(id="t1", description="Test task")
        assert task.id == "t1"
        assert task.description == "Test task"
        assert task.status == TaskStatus.PENDING
        assert task.priority == TaskPriority.NORMAL

    def test_task_to_dict(self):
        """Test task serialization"""
        task = Task(id="t1", description="Test task")
        data = task.to_dict()
        assert data["id"] == "t1"
        assert data["description"] == "Test task"
        assert data["status"] == "pending"

    def test_task_from_dict(self):
        """Test task deserialization"""
        data = {
            "id": "t1",
            "description": "Test task",
            "status": "running",
            "priority": 5,
        }
        task = Task.from_dict(data)
        assert task.id == "t1"
        assert task.status == TaskStatus.RUNNING
        assert task.priority == TaskPriority.HIGH

    def test_task_is_ready(self):
        """Test task ready check"""
        task = Task(id="t1", description="Test task", dependencies=["t0"])
        assert not task.is_ready({"t2"})
        assert task.is_ready({"t0", "t2"})

    def test_task_is_ready_no_deps(self):
        """Test task ready with no dependencies"""
        task = Task(id="t1", description="Test task")
        assert task.is_ready(set())

    def test_task_is_terminal(self):
        """Test terminal status check"""
        task = Task(id="t1", description="Test task")
        assert not task.is_terminal()

        task.status = TaskStatus.COMPLETED
        assert task.is_terminal()

        task.status = TaskStatus.FAILED
        assert task.is_terminal()

        task.status = TaskStatus.CANCELLED
        assert task.is_terminal()

    def test_task_start(self):
        """Test task start"""
        task = Task(id="t1", description="Test task")
        task.start()
        assert task.status == TaskStatus.RUNNING
        assert task.started_at is not None

    def test_task_complete(self):
        """Test task complete"""
        task = Task(id="t1", description="Test task")
        task.start()
        task.complete(result="done")
        assert task.status == TaskStatus.COMPLETED
        assert task.result == "done"
        assert task.completed_at is not None

    def test_task_fail(self):
        """Test task fail"""
        task = Task(id="t1", description="Test task")
        task.start()
        task.fail(error="something went wrong")
        assert task.status == TaskStatus.FAILED
        assert task.error == "something went wrong"

    def test_task_cancel(self):
        """Test task cancel"""
        task = Task(id="t1", description="Test task")
        task.cancel()
        assert task.status == TaskStatus.CANCELLED

    def test_task_block(self):
        """Test task block"""
        task = Task(id="t1", description="Test task")
        task.block()
        assert task.status == TaskStatus.BLOCKED


class TestTaskNode:
    """Test TaskNode dataclass"""

    def test_create_node(self):
        """Test creating a task node"""
        node = TaskNode(id="n1", name="Node", description="Test node")
        assert node.id == "n1"
        assert node.name == "Node"
        assert node.status == TaskStatus.PENDING

    def test_node_to_task(self):
        """Test converting node to task"""
        node = TaskNode(
            id="n1",
            name="Node",
            description="Test node",
            priority=TaskPriority.HIGH,
        )
        task = node.to_task()
        assert task.id == "n1"
        assert task.description == "Test node"
        assert task.priority == TaskPriority.HIGH


class TestCompatibility:
    """Test compatibility aliases"""

    def test_task_status_enum_alias(self):
        """Test TaskStatusEnum is alias for TaskStatus"""
        assert TaskStatusEnum.PENDING == TaskStatus.PENDING
        assert TaskStatusEnum.RUNNING == TaskStatus.RUNNING

    def test_create_task_function(self):
        """Test create_task helper function"""
        task = create_task("t1", "Test task")
        assert task.id == "t1"
        assert task.description == "Test task"

    def test_generate_task_id(self):
        """Test task ID generation"""
        id1 = generate_task_id()
        id2 = generate_task_id()
        assert id1.startswith("task_")
        assert id1 != id2  # Should be unique