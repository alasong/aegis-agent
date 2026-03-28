"""
TaskCoordinator - 统一任务入口

核心职责：
1. 绑定 Session 上下文
2. 自动恢复/保存记忆
3. 统一任务执行流程
4. 支持单 Agent / Workflow / Swarm

架构：
┌─────────────────────────────────────────────────────┐
│                  TaskCoordinator                     │
│  ┌───────────────────────────────────────────────┐  │
│  │  execute(session_id, task)                    │  │
│  │  1. 获取/创建 Session                         │  │
│  │  2. 恢复记忆到 Agent                          │  │
│  │  3. 执行任务                                  │  │
│  │  4. 保存记忆                                  │  │
│  │  5. 保存输出                                  │  │
│  └───────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────┘

使用：
    coordinator = TaskCoordinator()
    result = coordinator.execute(
        session_id="s_abc123",
        agent_name="developer",
        input="写个函数"
    )
"""

import threading
import time
import uuid
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class TaskStatus(Enum):
    """任务状态"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ExecutionMode(Enum):
    """执行模式"""
    SINGLE_AGENT = "single_agent"     # 单 Agent
    WORKFLOW = "workflow"              # 工作流
    SWARM = "swarm"                    # 群体智能


@dataclass
class TaskResult:
    """任务结果"""
    task_id: str
    status: TaskStatus
    output: Optional[str] = None
    error: Optional[str] = None
    files: List[str] = field(default_factory=list)
    execution_time: float = 0.0
    agent_name: str = ""
    session_id: str = ""
    created_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "status": self.status.value,
            "output": self.output,
            "error": self.error,
            "files": self.files,
            "execution_time": self.execution_time,
            "agent_name": self.agent_name,
            "session_id": self.session_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }


class TaskCoordinator:
    """
    任务协调器 - 统一任务入口

    所有任务通过此入口执行，自动绑定 Session 上下文。
    """

    def __init__(self, output_dir: str = "output"):
        """
        初始化协调器

        Args:
            output_dir: 输出目录
        """
        self.output_dir = output_dir
        self._tasks: Dict[str, TaskResult] = {}

    def execute(
        self,
        input_text: str,
        session_id: Optional[str] = None,
        agent_name: str = "developer",
        mode: ExecutionMode = ExecutionMode.SINGLE_AGENT,
        config: Optional[Dict[str, Any]] = None,
        verbose: bool = True,
        debug: bool = False,
        timeout: int = 300,
    ) -> TaskResult:
        """
        执行任务（同步）

        Args:
            input_text: 输入内容
            session_id: 会话 ID（可选，不指定则自动创建临时会话）
            agent_name: Agent 名称
            mode: 执行模式
            config: 配置
            verbose: 详细输出
            debug: 调试模式
            timeout: 超时时间（秒）

        Returns:
            TaskResult: 任务结果
        """
        task_id = str(uuid.uuid4())
        start_time = time.time()

        # 创建任务记录
        result = TaskResult(
            task_id=task_id,
            status=TaskStatus.RUNNING,
            agent_name=agent_name,
            session_id=session_id or "",
        )
        self._tasks[task_id] = result

        try:
            # === 1. 获取/创建 Session ===
            from simple_agent.services.session_output import (
                get_session_output_manager,
                SessionType,
            )
            session_manager = get_session_output_manager()

            if session_id:
                # 切换到指定会话
                session_manager.switch_session(session_id)
            else:
                # 使用当前会话或创建临时会话
                current = session_manager.get_current_session()
                if not current:
                    session_manager.create_session(SessionType.TEMPORARY)

            current_session = session_manager.get_current_session()
            if current_session:
                result.session_id = current_session.session_id

            # === 2. 创建 Agent 并恢复记忆 ===
            from simple_agent.builtin_agents import create_builtin_agent
            from simple_agent.core.llm import OpenAILLM

            agent = create_builtin_agent(agent_name, OpenAILLM())

            # 恢复记忆
            if current_session and current_session.memory:
                if hasattr(agent, "memory") and hasattr(agent.memory, "messages"):
                    agent.memory.messages = current_session.memory.copy()
                    print(f"[TaskCoordinator] 恢复 {len(current_session.memory)} 条历史消息")

            # === 3. 执行任务 ===
            print(f"[TaskCoordinator] 执行任务: {task_id[:8]}... Agent: {agent_name}")

            if mode == ExecutionMode.SINGLE_AGENT:
                output = self._execute_single_agent(
                    agent, input_text, verbose, debug, timeout
                )
            elif mode == ExecutionMode.WORKFLOW:
                output = self._execute_workflow(agent, input_text, config, verbose, debug, timeout)
            elif mode == ExecutionMode.SWARM:
                output = self._execute_swarm(agent, input_text, config, verbose, debug, timeout)
            else:
                raise ValueError(f"未知的执行模式: {mode}")

            # === 4. 保存记忆和输出 ===
            if current_session:
                # 保存对话记忆
                if hasattr(agent, "memory") and hasattr(agent.memory, "messages"):
                    session_manager.save_memory(agent.memory.messages)

                # 保存输出
                session_manager.save_output(
                    task_id=task_id,
                    input_text=input_text,
                    result=output,
                )
                print(f"[TaskCoordinator] 保存到 Session: {current_session.session_id}")

            # 更新结果
            result.status = TaskStatus.COMPLETED
            result.output = output
            result.execution_time = time.time() - start_time
            result.completed_at = datetime.now()

        except Exception as e:
            result.status = TaskStatus.FAILED
            result.error = str(e)
            result.execution_time = time.time() - start_time
            result.completed_at = datetime.now()
            print(f"[TaskCoordinator] 任务失败: {e}")

        return result

    def _execute_single_agent(
        self,
        agent: Any,
        input_text: str,
        verbose: bool,
        debug: bool,
        timeout: int,
    ) -> str:
        """执行单 Agent 任务"""
        result_container = {"result": None, "error": None}

        def target():
            try:
                result_container["result"] = agent.run(input_text, verbose=verbose, debug=debug)
            except Exception as e:
                result_container["error"] = e

        thread = threading.Thread(target=target)
        thread.start()
        thread.join(timeout=timeout)

        if thread.is_alive():
            raise TimeoutError(f"Agent 执行超时（{timeout}秒）")

        if result_container["error"]:
            raise result_container["error"]

        return result_container["result"]

    def _execute_workflow(
        self,
        agent: Any,
        input_text: str,
        config: Optional[Dict[str, Any]],
        verbose: bool,
        debug: bool,
        timeout: int,
    ) -> str:
        """执行 Workflow（TODO）"""
        # 暂时使用单 Agent
        return self._execute_single_agent(agent, input_text, verbose, debug, timeout)

    def _execute_swarm(
        self,
        agent: Any,
        input_text: str,
        config: Optional[Dict[str, Any]],
        verbose: bool,
        debug: bool,
        timeout: int,
    ) -> str:
        """执行 Swarm（TODO）"""
        # 暂时使用单 Agent
        return self._execute_single_agent(agent, input_text, verbose, debug, timeout)

    def get_task(self, task_id: str) -> Optional[TaskResult]:
        """获取任务结果"""
        return self._tasks.get(task_id)

    def list_tasks(self, session_id: Optional[str] = None) -> List[TaskResult]:
        """列出任务"""
        tasks = list(self._tasks.values())
        if session_id:
            tasks = [t for t in tasks if t.session_id == session_id]
        return tasks


# 全局单例
_coordinator: Optional[TaskCoordinator] = None


def get_coordinator() -> TaskCoordinator:
    """获取全局协调器"""
    global _coordinator
    if _coordinator is None:
        _coordinator = TaskCoordinator()
    return _coordinator


def reset_coordinator():
    """重置协调器"""
    global _coordinator
    _coordinator = None