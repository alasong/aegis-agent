"""
Async Parallel Agent Executor - 真正的异步并行 Agent 执行器

特性：
- 使用 asyncio.gather() 实现真正的并发执行
- 异步 Agent 池获取/释放
- 超时处理
- 错误隔离
"""

import asyncio
from typing import Optional, Dict, Any, List
from dataclasses import dataclass
import time


@dataclass
class AsyncTaskResult:
    """异步任务结果"""
    agent_type: str
    success: bool
    output: str
    error: Optional[str] = None
    duration_ms: float = 0.0


class AsyncParallelAgentExecutor:
    """
    异步并行 Agent 执行器

    使用 asyncio 实现真正的并发执行
    """

    def __init__(
        self,
        agent_pool=None,
        context_pool=None,
        default_timeout: float = 300.0
    ):
        """
        初始化执行器

        Args:
            agent_pool: Agent 实例池（需支持异步）
            context_pool: Context 模板池
            default_timeout: 默认超时时间（秒）
        """
        self.agent_pool = agent_pool
        self.context_pool = context_pool
        self._default_timeout = default_timeout
        self._stats = {
            "tasks_executed": 0,
            "parallel_tasks": 0,
            "errors": 0,
            "total_time_ms": 0.0
        }

    async def execute_single(
        self,
        agent_type: str,
        task_input: str,
        session=None,
        timeout: Optional[float] = None
    ) -> AsyncTaskResult:
        """
        执行单个任务

        Args:
            agent_type: Agent 类型
            task_input: 任务输入
            session: 会话上下文
            timeout: 超时时间

        Returns:
            任务结果
        """
        start_time = time.time()
        timeout = timeout or self._default_timeout

        try:
            # 获取上下文
            if self.context_pool:
                context = self.context_pool.bind(agent_type, session)
            else:
                from simple_agent.core.context_space import AgentContext, AgentConfig
                context = AgentContext(AgentConfig(
                    agent_type=agent_type,
                    system_prompt=f"You are a {agent_type}"
                ))

            # 获取 Agent
            if self.agent_pool:
                agent = self.agent_pool.acquire(agent_type, context)
            else:
                from simple_agent.core.stateless_agent import StatelessAgent
                agent = StatelessAgent()
                agent.switch_context(context)

            try:
                # 执行任务（使用 asyncio 超时）
                async def run_task():
                    # 如果 Agent 有异步接口，直接调用
                    if hasattr(agent, 'run_async'):
                        return await agent.run_async(task_input)
                    # 否则在线程池中执行同步方法
                    loop = asyncio.get_event_loop()
                    return await loop.run_in_executor(
                        None,
                        lambda: agent.run(task_input)
                    )

                result = await asyncio.wait_for(run_task(), timeout=timeout)

                duration_ms = (time.time() - start_time) * 1000
                self._stats["tasks_executed"] += 1

                return AsyncTaskResult(
                    agent_type=agent_type,
                    success=True,
                    output=result,
                    duration_ms=duration_ms
                )

            finally:
                # 释放 Agent
                if self.agent_pool:
                    self.agent_pool.release(agent)

        except asyncio.TimeoutError:
            duration_ms = (time.time() - start_time) * 1000
            self._stats["errors"] += 1
            return AsyncTaskResult(
                agent_type=agent_type,
                success=False,
                output="",
                error=f"Task timeout after {timeout}s",
                duration_ms=duration_ms
            )

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            self._stats["errors"] += 1
            return AsyncTaskResult(
                agent_type=agent_type,
                success=False,
                output="",
                error=str(e),
                duration_ms=duration_ms
            )

    async def execute_parallel(
        self,
        tasks: List[Dict[str, Any]],
        session=None,
        timeout: Optional[float] = None
    ) -> List[AsyncTaskResult]:
        """
        并行执行多个任务

        Args:
            tasks: 任务列表 [{"agent_type": str, "input": str}, ...]
            session: 会话上下文
            timeout: 总超时时间

        Returns:
            任务结果列表
        """
        start_time = time.time()
        timeout = timeout or self._default_timeout

        # 创建任务协程
        coroutines = [
            self.execute_single(
                task["agent_type"],
                task["input"],
                session,
                timeout
            )
            for task in tasks
        ]

        # 并行执行
        results = await asyncio.gather(*coroutines, return_exceptions=True)

        # 处理异常
        final_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                final_results.append(AsyncTaskResult(
                    agent_type=tasks[i]["agent_type"],
                    success=False,
                    output="",
                    error=str(result)
                ))
            else:
                final_results.append(result)

        duration_ms = (time.time() - start_time) * 1000
        self._stats["parallel_tasks"] += len(tasks)
        self._stats["total_time_ms"] += duration_ms

        return final_results

    async def execute_pipeline(
        self,
        stages: List[List[Dict[str, Any]]],
        session=None,
        timeout_per_stage: Optional[float] = None
    ) -> List[List[AsyncTaskResult]]:
        """
        管道执行：阶段内并行，阶段间串行

        Args:
            stages: 阶段列表，每个阶段是任务列表
            session: 会话上下文
            timeout_per_stage: 每阶段超时时间

        Returns:
            每阶段的结果列表
        """
        all_results = []

        for stage_idx, stage_tasks in enumerate(stages):
            stage_results = await self.execute_parallel(
                stage_tasks,
                session,
                timeout_per_stage
            )
            all_results.append(stage_results)

            # 检查是否全部失败
            if not any(r.success for r in stage_results):
                # 阶段完全失败，停止管道
                break

        return all_results

    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        stats = self._stats.copy()

        if stats["tasks_executed"] > 0:
            stats["avg_time_ms"] = stats["total_time_ms"] / stats["tasks_executed"]
        else:
            stats["avg_time_ms"] = 0

        # 添加池统计
        if self.agent_pool:
            stats["agent_pool"] = self.agent_pool.get_stats()
        if self.context_pool:
            stats["context_pool"] = self.context_pool.get_stats()

        return stats


async def run_parallel_agents(
    tasks: List[Dict[str, Any]],
    agent_pool=None,
    context_pool=None,
    timeout: float = 300.0
) -> List[AsyncTaskResult]:
    """
    便捷函数：并行执行多个 Agent 任务

    Args:
        tasks: 任务列表
        agent_pool: Agent 池
        context_pool: Context 池
        timeout: 超时时间

    Returns:
        任务结果列表
    """
    executor = AsyncParallelAgentExecutor(agent_pool, context_pool, timeout)
    return await executor.execute_parallel(tasks)