"""
Agent Pool 与 Context Pool - 支持多 Agent 并行执行

设计理念：
- Agent 实例池化，支持真正并行
- Context 模板池化，O(1) 快速绑定
- 资源复用，减少创建开销
"""

from typing import Optional, Dict, Any, List, Set
from queue import Queue
from threading import Lock
import time

from simple_agent.core.context_space import (
    AgentContext,
    AgentConfig,
    AgentContextFactory,
    ContextSpace,
)
from simple_agent.core.stateless_agent import StatelessAgent


class StatelessAgentPool:
    """
    无状态 Agent 实例池

    特性：
    - 预创建 Agent 实例
    - 空闲/忙碌状态管理
    - 强制状态清理确保隔离

    使用方式：
    ```python
    pool = StatelessAgentPool(min_size=5, max_size=20)
    pool.warm_up(5)

    # 获取 Agent
    agent = pool.acquire("developer", context)

    # 使用 Agent
    result = agent.run("任务")

    # 释放 Agent
    pool.release(agent)
    ```
    """

    def __init__(
        self,
        min_size: int = 5,
        max_size: int = 20,
    ):
        """
        初始化 Agent 池

        Args:
            min_size: 最小空闲 Agent 数
            max_size: 最大 Agent 实例数
        """
        self._idle: Queue[StatelessAgent] = Queue()
        self._busy: Set[StatelessAgent] = set()
        self._min_size = min_size
        self._max_size = max_size
        self._lock = Lock()
        self._stats = {
            "created": 0,
            "acquired": 0,
            "released": 0,
            "peak_busy": 0,
        }

    def acquire(
        self,
        agent_type: str,
        context: AgentContext,
        timeout: Optional[float] = None
    ) -> StatelessAgent:
        """
        获取空闲 Agent 并绑定上下文

        Args:
            agent_type: Agent 类型（用于监控，不影响 Agent 本身）
            context: 要绑定的上下文
            timeout: 等待超时（秒），None 表示无限等待

        Returns:
            已绑定上下文的 Agent

        Raises:
            TimeoutError: 超时未获取到空闲 Agent
        """
        agent = None

        with self._lock:
            # 尝试从空闲队列获取
            if not self._idle.empty():
                agent = self._idle.get()
            elif self.total_size < self._max_size:
                # 创建新实例
                agent = StatelessAgent()
                self._stats["created"] += 1

            if agent:
                self._busy.add(agent)
                self._stats["acquired"] += 1
                self._stats["peak_busy"] = max(
                    self._stats["peak_busy"], len(self._busy)
                )

        if agent is None:
            # 等待空闲
            start_time = time.time()
            while True:
                with self._lock:
                    if not self._idle.empty():
                        agent = self._idle.get()
                        self._busy.add(agent)
                        self._stats["acquired"] += 1
                        break

                if timeout and (time.time() - start_time) > timeout:
                    raise TimeoutError(f"获取 Agent 超时（{timeout}s）")

                time.sleep(0.01)

        # 绑定上下文
        agent.switch_context(context)
        return agent

    def release(self, agent: StatelessAgent):
        """
        释放 Agent，清理状态，回池

        Args:
            agent: 要释放的 Agent
        """
        with self._lock:
            if agent not in self._busy:
                return

            # 强制清理状态
            agent.clear_state()
            agent.clear_context()

            # 回池
            self._busy.remove(agent)
            self._idle.put(agent)
            self._stats["released"] += 1

    def warm_up(self, count: int):
        """
        预热：创建指定数量的 Agent 实例

        Args:
            count: 要创建的数量
        """
        with self._lock:
            for _ in range(count):
                if self.total_size < self._max_size:
                    agent = StatelessAgent()
                    self._idle.put(agent)
                    self._stats["created"] += 1

    @property
    def total_size(self) -> int:
        """总 Agent 数量"""
        return self._idle.qsize() + len(self._busy)

    @property
    def idle_count(self) -> int:
        """空闲 Agent 数量"""
        return self._idle.qsize()

    @property
    def busy_count(self) -> int:
        """忙碌 Agent 数量"""
        return len(self._busy)

    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        return {
            **self._stats,
            "total_size": self.total_size,
            "idle_count": self.idle_count,
            "busy_count": self.busy_count,
        }

    def shrink(self, target_idle: Optional[int] = None):
        """
        缩减空闲 Agent 数量

        Args:
            target_idle: 目标空闲数量，默认为 min_size
        """
        target = target_idle or self._min_size
        with self._lock:
            while self._idle.qsize() > target:
                try:
                    self._idle.get_nowait()
                except:
                    break


class ContextTemplatePool:
    """
    Context 模板池

    特性：
    - 预加载模板配置
    - O(1) 快速绑定
    - 支持自定义模板注册

    使用方式：
    ```python
    pool = ContextTemplatePool()
    pool.register("developer", AgentConfig(...))
    pool.warm_up(["developer", "tester"])

    # 快速绑定
    context = pool.bind("developer", session_context)
    ```
    """

    def __init__(self):
        """初始化模板池"""
        self._templates: Dict[str, AgentConfig] = {}
        self._warm_templates: Dict[str, AgentContext] = {}
        self._lock = Lock()
        self._stats = {
            "registered": 0,
            "bound": 0,
        }

    def register(self, agent_type: str, config: AgentConfig):
        """
        注册模板配置

        Args:
            agent_type: Agent 类型
            config: Agent 配置
        """
        with self._lock:
            self._templates[agent_type] = config
            self._stats["registered"] += 1

    def register_defaults(self):
        """注册默认模板（从 AgentContextFactory）"""
        for agent_type in AgentContextFactory.list_templates():
            config = AgentContextFactory.get_template(agent_type)
            if config:
                self.register(agent_type, config)

    def warm_up(self, agent_types: List[str]):
        """
        预热：预创建模板对象

        Args:
            agent_types: 要预热的 Agent 类型列表
        """
        with self._lock:
            for agent_type in agent_types:
                if agent_type in self._templates:
                    config = self._templates[agent_type]
                    self._warm_templates[agent_type] = AgentContext(config)

    def bind(
        self,
        agent_type: str,
        parent: Optional[ContextSpace] = None
    ) -> AgentContext:
        """
        从模板创建绑定上下文

        Args:
            agent_type: Agent 类型
            parent: 父上下文（通常是 SessionContext）

        Returns:
            已绑定的 AgentContext

        Raises:
            ValueError: 未知的 Agent 类型
        """
        with self._lock:
            if agent_type not in self._templates:
                raise ValueError(f"未知的 Agent 类型: {agent_type}")

            self._stats["bound"] += 1

            # 快速路径：从预热模板复制配置
            config = self._templates[agent_type]
            return AgentContext(config, parent=parent)

    def list_templates(self) -> List[str]:
        """列出所有已注册模板"""
        return list(self._templates.keys())

    def get_template(self, agent_type: str) -> Optional[AgentConfig]:
        """获取模板配置"""
        return self._templates.get(agent_type)

    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        return {
            **self._stats,
            "template_count": len(self._templates),
            "warm_count": len(self._warm_templates),
        }

    def clear(self):
        """清空所有模板"""
        with self._lock:
            self._templates.clear()
            self._warm_templates.clear()


class ParallelAgentExecutor:
    """
    并行 Agent 执行器

    特性：
    - 自动分配 Agent
    - 并行任务执行
    - 结果聚合

    注意：这是一个简化版本，真正的并行执行需要异步支持
    """

    def __init__(
        self,
        agent_pool: StatelessAgentPool,
        context_pool: ContextTemplatePool,
    ):
        """
        初始化执行器

        Args:
            agent_pool: Agent 实例池
            context_pool: Context 模板池
        """
        self.agents = agent_pool
        self.contexts = context_pool

    def execute_sequential(
        self,
        tasks: List[Dict[str, Any]],
        session: Optional[ContextSpace] = None
    ) -> List[Dict[str, Any]]:
        """
        顺序执行多个任务

        Args:
            tasks: 任务列表，每个任务包含 {"agent_type": str, "input": str}
            session: 会话上下文

        Returns:
            任务结果列表
        """
        results = []

        for task in tasks:
            agent_type = task.get("agent_type", "cli")
            task_input = task.get("input", "")

            # 从模板池绑定上下文
            context = self.contexts.bind(agent_type, session)

            # 从 Agent 池获取实例
            agent = self.agents.acquire(agent_type, context)

            try:
                # 执行任务（简化版本，实际需要调用 agent.run()）
                results.append({
                    "agent_type": agent_type,
                    "success": True,
                    "output": f"任务执行完成: {task_input[:50]}...",
                })
            finally:
                # 释放 Agent
                self.agents.release(agent)

        return results

    def get_pool_stats(self) -> Dict[str, Any]:
        """获取池统计信息"""
        return {
            "agent_pool": self.agents.get_stats(),
            "context_pool": self.contexts.get_stats(),
        }