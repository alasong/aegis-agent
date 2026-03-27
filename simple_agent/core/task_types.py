"""
统一任务类型定义

整合分散在多处的 Task、TaskStatus、TaskPriority 定义，
提供单一真相来源（Single Source of Truth）。

Usage:
    from simple_agent.core.task_types import Task, TaskStatus, TaskPriority

    task = Task(id="t1", description="任务描述")
    if task.status == TaskStatus.PENDING:
        task.start()
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
import time


class TaskStatus(str, Enum):
    """
    任务状态枚举（统一版本）

    继承 str 和 Enum 以支持 JSON 序列化和字符串比较。

    状态转换图:
        PENDING → RUNNING → COMPLETED
            ↓          ↓
        CANCELLED   FAILED
            ↓
        BLOCKED (有未完成依赖)
    """
    PENDING = "pending"          # 等待执行
    READY = "ready"              # 可执行（依赖已满足）
    RUNNING = "running"          # 执行中
    COMPLETED = "completed"      # 已完成
    FAILED = "failed"            # 失败
    CANCELLED = "cancelled"      # 已取消
    BLOCKED = "blocked"          # 被阻塞
    CONFIRMING = "confirming"    # 等待用户确认（交互式任务）


class TaskPriority(int, Enum):
    """
    任务优先级枚举

    数字越大优先级越高。
    """
    LOW = 1
    NORMAL = 3
    HIGH = 5
    CRITICAL = 10


@dataclass
class Task:
    """
    统一任务定义

    整合 swarm/task_scheduler.Task, core/dependency_graph.TaskNode,
    core/task_handle.TaskStatus 的核心属性。

    Attributes:
        id: 唯一标识
        description: 任务描述
        required_skills: 所需技能列表
        dependencies: 依赖任务 ID 列表
        priority: 优先级
        status: 当前状态
        assigned_to: 分配的 Agent ID
        result: 执行结果
        error: 错误信息
        created_at: 创建时间
        started_at: 开始时间
        completed_at: 完成时间
        metadata: 扩展元数据
    """
    id: str
    description: str
    required_skills: List[str] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)
    priority: TaskPriority = TaskPriority.NORMAL
    status: TaskStatus = TaskStatus.PENDING
    assigned_to: Optional[str] = None
    result: Optional[Any] = None
    error: Optional[str] = None
    created_at: float = field(default_factory=time.time)
    started_at: Optional[float] = None
    completed_at: Optional[float] = None
    retry_count: int = 0
    max_retries: int = 3
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """序列化为字典"""
        return {
            "id": self.id,
            "description": self.description,
            "required_skills": self.required_skills,
            "dependencies": self.dependencies,
            "priority": self.priority.value,
            "status": self.status.value,
            "assigned_to": self.assigned_to,
            "result": self.result,
            "error": self.error,
            "created_at": self.created_at,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "retry_count": self.retry_count,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Task":
        """从字典反序列化"""
        # 处理枚举转换
        if "status" in data and isinstance(data["status"], str):
            data["status"] = TaskStatus(data["status"])
        if "priority" in data and isinstance(data["priority"], (int, str)):
            data["priority"] = TaskPriority(int(data["priority"]))
        return cls(**data)

    def is_ready(self, completed_tasks: set) -> bool:
        """检查任务是否准备执行（依赖已满足）"""
        if self.status not in (TaskStatus.PENDING, TaskStatus.BLOCKED):
            return False
        return all(dep in completed_tasks for dep in self.dependencies)

    def is_terminal(self) -> bool:
        """检查任务是否处于终态"""
        return self.status in (
            TaskStatus.COMPLETED,
            TaskStatus.FAILED,
            TaskStatus.CANCELLED,
        )

    def start(self) -> None:
        """标记任务开始"""
        self.status = TaskStatus.RUNNING
        self.started_at = time.time()

    def complete(self, result: Any = None) -> None:
        """标记任务完成"""
        self.status = TaskStatus.COMPLETED
        self.completed_at = time.time()
        if result is not None:
            self.result = result

    def fail(self, error: str) -> None:
        """标记任务失败"""
        self.status = TaskStatus.FAILED
        self.completed_at = time.time()
        self.error = error

    def cancel(self) -> None:
        """取消任务"""
        self.status = TaskStatus.CANCELLED
        self.completed_at = time.time()

    def block(self) -> None:
        """阻塞任务"""
        self.status = TaskStatus.BLOCKED


@dataclass
class TaskNode:
    """
    任务节点（用于依赖图）

    兼容 core/dependency_graph.TaskNode 的简化版本。
    """
    id: str
    name: str
    description: str
    agent_type: Optional[str] = None
    estimated_time: float = 1.0
    priority: TaskPriority = TaskPriority.NORMAL
    status: TaskStatus = TaskStatus.PENDING
    result: Optional[Any] = None
    error: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_task(self) -> Task:
        """转换为 Task"""
        return Task(
            id=self.id,
            description=self.description,
            priority=self.priority,
            status=self.status,
            result=self.result,
            error=self.error,
            metadata=self.metadata,
        )


# ==================== 兼容性别名 ====================

# 兼容 core/task_handle.py
TaskStatusEnum = TaskStatus

# 兼容旧代码的便捷函数
def create_task(id: str, description: str, **kwargs) -> Task:
    """创建任务的便捷函数"""
    return Task(id=id, description=description, **kwargs)


def generate_task_id() -> str:
    """生成唯一的任务 ID"""
    import random
    timestamp = int(time.time() * 1000)
    random_suffix = random.randint(1000, 9999)
    return f"task_{timestamp}_{random_suffix}"