"""
Self-Healing Coordinator - Unified self-healing coordinator
"""

import time
import traceback
from typing import Optional, Dict, Any, List, Tuple
from datetime import datetime
from enum import Enum
from dataclasses import dataclass, field

from .strategies import (
    RecoveryStrategy,
    RecoveryResult,
    CircuitBreaker,
    FallbackProvider,
    FallbackResult,
    MemoryCompactor,
    MemorySummary,
    AgentPool,
    GracefulDegradation,
)
from .checkpoint import (
    ExecutionCheckpoint,
    TaskResumer,
    IncrementalCheckpointManager,
)


# ==================== Core Layer - Exception Types & Reports ====================


class ExceptionType(Enum):
    """异常类型"""

    LLM_ERROR = "llm_error"
    TOOL_ERROR = "tool_error"
    MEMORY_ERROR = "memory_error"
    NETWORK_ERROR = "network_error"
    TIMEOUT_ERROR = "timeout_error"
    AGENT_CRASH = "agent_crash"
    UNKNOWN = "unknown"


@dataclass
class ExceptionReport:
    """异常报告"""

    exception_type: ExceptionType
    error_message: str
    stack_trace: str
    agent_name: str
    task_description: str
    timestamp: str
    context: Dict[str, Any] = field(default_factory=dict)
    recovery_suggestions: List[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "exception_type": self.exception_type.value,
            "error_message": self.error_message,
            "stack_trace": self.stack_trace,
            "agent_name": self.agent_name,
            "task_description": self.task_description,
            "timestamp": self.timestamp,
            "context": self.context,
            "recovery_suggestions": self.recovery_suggestions,
        }


from dataclasses import dataclass, field


class ExceptionDiagnoser:
    """
    异常诊断器 - 识别异常类型和根本原因

    支持 5 种异常类型的自动识别和诊断建议生成
    """

    EXCEPTION_MAPPINGS = {
        "ConnectionError": ExceptionType.NETWORK_ERROR,
        "TimeoutError": ExceptionType.TIMEOUT_ERROR,
        "TimeoutException": ExceptionType.TIMEOUT_ERROR,
        "requests.exceptions.RequestException": ExceptionType.NETWORK_ERROR,
        "requests.exceptions.Timeout": ExceptionType.TIMEOUT_ERROR,
        "openai.APIError": ExceptionType.LLM_ERROR,
        "openai.APIConnectionError": ExceptionType.NETWORK_ERROR,
    }

    def diagnose(
        self, exception: Exception, context: Dict[str, Any]
    ) -> ExceptionReport:
        """诊断异常"""
        exception_type = self._identify_exception_type(exception)
        stack_trace = traceback.format_exc()
        root_cause = self._analyze_root_cause(exception_type, exception, context)
        recovery_suggestions = self._generate_recovery_suggestions(
            exception_type, root_cause, context
        )

        return ExceptionReport(
            exception_type=exception_type,
            error_message=str(exception),
            stack_trace=stack_trace,
            agent_name=context.get("agent_name", "Unknown"),
            task_description=context.get("task_description", ""),
            timestamp=datetime.now().isoformat(),
            context=context,
            recovery_suggestions=recovery_suggestions,
        )

    def _identify_exception_type(self, exception: Exception) -> ExceptionType:
        """识别异常类型"""
        exception_class = exception.__class__.__name__
        module = exception.__class__.__module__

        for key, exc_type in self.EXCEPTION_MAPPINGS.items():
            if key in exception_class or f"{module}.{exception_class}" == key:
                return exc_type

        if (
            "network" in str(exception).lower()
            or "connection" in str(exception).lower()
        ):
            return ExceptionType.NETWORK_ERROR
        elif (
            "timeout" in str(exception).lower() or "timed out" in str(exception).lower()
        ):
            return ExceptionType.TIMEOUT_ERROR
        elif "llm" in str(exception).lower() or "openai" in str(exception).lower():
            return ExceptionType.LLM_ERROR
        elif "tool" in str(exception).lower():
            return ExceptionType.TOOL_ERROR

        return ExceptionType.UNKNOWN

    def _analyze_root_cause(
        self,
        exception_type: ExceptionType,
        exception: Exception,
        context: Dict[str, Any],
    ) -> str:
        """分析根本原因"""
        if exception_type == ExceptionType.NETWORK_ERROR:
            return "网络连接问题，可能是 API 服务不可用或防火墙阻止"
        elif exception_type == ExceptionType.TIMEOUT_ERROR:
            return "请求超时，可能是服务负载过高或网络延迟"
        elif exception_type == ExceptionType.LLM_ERROR:
            return "LLM API 调用失败，可能是配额不足或服务异常"
        elif exception_type == ExceptionType.TOOL_ERROR:
            tool_name = context.get("failed_tool", "Unknown")
            return f"工具 {tool_name} 执行失败，可能是参数错误或环境不满足"
        elif exception_type == ExceptionType.AGENT_CRASH:
            return "Agent 进程崩溃，可能是内存溢出或严重错误"
        return f"未知错误：{str(exception)}"

    def _generate_recovery_suggestions(
        self, exception_type: ExceptionType, root_cause: str, context: Dict[str, Any]
    ) -> List[str]:
        """生成恢复建议"""
        suggestions = []

        if exception_type == ExceptionType.NETWORK_ERROR:
            suggestions.extend(
                [
                    "检查网络连接是否正常",
                    "尝试切换到备用 API 端点",
                    "使用本地缓存的数据",
                ]
            )
        elif exception_type == ExceptionType.TIMEOUT_ERROR:
            suggestions.extend(["增加超时时间", "减小任务复杂度", "分批处理大数据"])
        elif exception_type == ExceptionType.LLM_ERROR:
            suggestions.extend(
                [
                    "检查 API 配额是否充足",
                    "切换到备用 LLM 服务",
                    "简化提示词减少 token 消耗",
                ]
            )
        elif exception_type == ExceptionType.TOOL_ERROR:
            suggestions.extend(
                [
                    "检查工具参数是否正确",
                    "确认工具依赖的环境",
                    "尝试替代工具完成相同功能",
                ]
            )
        elif exception_type == ExceptionType.AGENT_CRASH:
            suggestions.extend(
                ["重新生成 Agent 实例", "清理内存释放资源", "分解任务为更小的子任务"]
            )

        return suggestions


class AgentRegenerator:
    """
    Agent 重新生成器 - 克隆/调整配置/切换备用 Agent

    根据失败次数自动选择策略：
    - 第 1 次失败：克隆 Agent（保持配置重试）
    - 第 2 次失败：调整配置（增加迭代次数）
    - 多次失败：切换到备用 Agent
    """

    def __init__(self):
        self._agent_history: Dict[str, List[Dict]] = {}
        self._failure_count: Dict[str, int] = {}

    def regenerate(self, failed_agent: Any, exception_report: ExceptionReport) -> Any:
        """重新生成 Agent"""
        agent_name = failed_agent.name
        agent_key = f"{agent_name}_{failed_agent.instance_id or 'default'}"

        if agent_key not in self._failure_count:
            self._failure_count[agent_key] = 0
        self._failure_count[agent_key] += 1

        failure_count = self._failure_count[agent_key]

        if failure_count == 1:
            return self._clone_agent(failed_agent)
        elif failure_count == 2:
            return self._regenerate_with_adjusted_config(failed_agent)
        else:
            return self._switch_to_backup_agent(failed_agent)

    def _clone_agent(self, original: Any) -> Any:
        """克隆 Agent"""
        return original.clone()

    def _regenerate_with_adjusted_config(self, original: Any) -> Any:
        """调整配置后重新生成"""
        from simple_agent.core.agent import Agent

        new_max_iterations = min(original.max_iterations + 5, 30)
        new_agent = Agent(
            llm=original.llm,
            system_prompt=original.system_prompt,
            name=original.name,
            version=original.version,
            description=original.description,
            max_iterations=new_max_iterations,
            instance_id=f"{original.instance_id}_v2" if original.instance_id else "v2",
        )

        for tool in original.tool_registry.get_all_tools():
            new_agent.tool_registry.register(tool)

        return new_agent

    def _switch_to_backup_agent(self, failed_agent: Any) -> Any:
        """切换到备用 Agent"""
        from simple_agent.builtin_agents import get_agent

        backup_names = {
            "planner": ["developer", "architect"],
            "developer": ["planner", "architect"],
            "architect": ["developer", "planner"],
            "reviewer": ["developer", "tester"],
            "tester": ["developer", "reviewer"],
        }

        agent_name = failed_agent.name.lower()
        backup_list = backup_names.get(agent_name, [])

        for backup_name in backup_list:
            try:
                backup = get_agent(backup_name)
                print(f"[自愈] 切换到备用 Agent: {backup_name}")
                return backup
            except (ImportError, ValueError):
                continue

        print(f"[自愈] 重新创建 {agent_name} Agent")
        return failed_agent.clone()


# ==================== Unified Coordinator ====================


class SelfHealingCoordinator:
    """
    统一自愈协调器

    集成核心层和增强层的所有自愈能力:
    - 核心层：异常诊断、Agent 再生、任务恢复
    - 增强层：熔断器、降级、记忆压缩、Agent 池、增量检查点、优雅降级
    """

    def __init__(self, checkpoint_dir: str = "./checkpoints"):
        # Core Layer
        self.diagnoser = ExceptionDiagnoser()
        self.regenerator = AgentRegenerator()
        self.resumer = TaskResumer(checkpoint_dir=checkpoint_dir)

        # Enhancement Layer
        self.circuit_breaker = CircuitBreaker()
        self.fallback_provider = FallbackProvider()
        self.memory_compactor = MemoryCompactor()
        self.agent_pool = AgentPool()
        self.incremental_checkpoint = IncrementalCheckpointManager(
            checkpoint_dir=checkpoint_dir
        )
        self.graceful_degradation = GracefulDegradation()

        self._max_recovery_attempts = 3

    def handle_exception(
        self,
        agent: Any,
        exception: Exception,
        task_description: str,
        context: Optional[Dict] = None,
    ) -> RecoveryResult:
        """处理异常，执行自愈流程"""
        start_time = time.time()

        ctx = context or {}
        ctx["agent_name"] = agent.name
        ctx["task_description"] = task_description

        report = self.diagnoser.diagnose(exception, ctx)

        print(f"\n[自愈协调器] 异常诊断完成:")
        print(f"  类型：{report.exception_type.value}")
        print(f"  原因：{self._truncate(report.error_message, 100)}")

        strategy = self._select_recovery_strategy(report)
        result = self._execute_recovery(agent, report, strategy, task_description)
        result.execution_time = time.time() - start_time

        return result

    def _record_healing_event(
        self,
        service_name: str,
        result: RecoveryResult,
        report: ExceptionReport,
        task_description: str,
    ):
        """Record healing event for evaluation"""
        pass

    def _record_operation(self, service_name: str):
        """Record operation for cascading failure protection"""
        pass

    def _select_recovery_strategy(self, report: ExceptionReport) -> RecoveryStrategy:
        exc_type = report.exception_type

        if exc_type == ExceptionType.TIMEOUT_ERROR:
            return RecoveryStrategy.RETRY
        elif exc_type == ExceptionType.NETWORK_ERROR:
            return RecoveryStrategy.RETRY
        elif exc_type == ExceptionType.LLM_ERROR:
            return RecoveryStrategy.SWITCH_AGENT
        elif exc_type == ExceptionType.AGENT_CRASH:
            return RecoveryStrategy.REGENERATE_AGENT
        elif exc_type == ExceptionType.TOOL_ERROR:
            if (
                "persistence" in report.error_message.lower()
                or "持久性" in report.error_message.lower()
            ):
                return RecoveryStrategy.SKIP_STEP
            return RecoveryStrategy.RETRY
        else:
            return RecoveryStrategy.REGENERATE_AGENT

    def _execute_recovery(
        self,
        agent: Any,
        report: ExceptionReport,
        strategy: RecoveryStrategy,
        task_description: str,
    ) -> RecoveryResult:
        if strategy == RecoveryStrategy.RETRY:
            print(f"[自愈] 策略：重试")
            return RecoveryResult(
                success=True, strategy=strategy, new_agent=agent, attempts=1
            )

        elif strategy == RecoveryStrategy.REGENERATE_AGENT:
            print(f"[自愈] 策略：重新生成 Agent")
            new_agent = self.regenerator.regenerate(agent, report)
            return RecoveryResult(
                success=True, strategy=strategy, new_agent=new_agent, attempts=1
            )

        elif strategy == RecoveryStrategy.SWITCH_AGENT:
            print(f"[自愈] 策略：切换备用 Agent")
            backup_agent = self.regenerator._switch_to_backup_agent(agent)
            return RecoveryResult(
                success=True, strategy=strategy, new_agent=backup_agent, attempts=1
            )

        elif strategy == RecoveryStrategy.DECOMPOSE_TASK:
            print(f"[自愈] 策略：分解任务")
            return RecoveryResult(
                success=False,
                strategy=strategy,
                error_message="任务过于复杂，需要分解为子任务",
                attempts=1,
            )

        elif strategy == RecoveryStrategy.SKIP_STEP:
            print(f"[自愈] 策略：跳过当前步骤")
            return RecoveryResult(
                success=True, strategy=strategy, new_agent=agent, attempts=1
            )

        else:
            return RecoveryResult(
                success=False,
                strategy=strategy,
                error_message="无法执行恢复",
                attempts=1,
            )

    def _truncate(self, text: str, max_len: int) -> str:
        if len(text) > max_len:
            return text[:max_len] + "..."
        return text

    # ----- Enhancement Layer Proxy Interfaces -----

    def can_execute_tool(self, tool_name: str, context: str = "") -> bool:
        """检查工具是否被熔断"""
        return self.circuit_breaker.can_execute(tool_name, context)

    def record_tool_result(self, tool_name: str, success: bool, error: str = ""):
        """记录工具执行结果"""
        if success:
            self.circuit_breaker.record_success(tool_name)
        else:
            self.circuit_breaker.record_failure(tool_name, error)

    def try_fallback(
        self, tool_name: str, args: Dict, error: str
    ) -> Optional[FallbackResult]:
        """尝试降级策略"""
        return self.fallback_provider.execute_fallback(tool_name, args, error)

    def try_compact_memory(
        self, messages: List[Dict], task_id: str = ""
    ) -> Tuple[List[Dict], Optional[MemorySummary]]:
        """尝试压缩记忆"""
        if self.memory_compactor.should_compact(messages):
            compressed, summary = self.memory_compactor.compact(messages, task_id)
            return compressed, summary
        return messages, None

    def warmup_agents(self, agent_names: List[str]):
        """预热 Agent 池"""
        self.agent_pool.warmup(agent_names)

    def get_agent(self, name: str) -> Optional[Any]:
        """从池中获取 Agent"""
        return self.agent_pool.get(name)

    def save_increment(self, task_id: str, delta_type: str, delta_data: Dict) -> int:
        """保存增量状态"""
        return self.incremental_checkpoint.save_increment(
            task_id, delta_type, delta_data
        )

    def save_checkpoint(
        self,
        task_id: str,
        agent: Any = None,
        iteration: int = 0,
        context: Optional[Dict] = None,
        memory_messages: Optional[List] = None,
        pending_actions: Optional[List] = None,
        completed_actions: Optional[List] = None,
    ) -> int:
        """保存检查点（兼容旧 API）"""
        delta_data = {
            "iteration": iteration,
            "context": context or {},
            "memory_messages": memory_messages or [],
            "pending_actions": pending_actions or [],
            "completed_actions": completed_actions or [],
        }
        if agent:
            delta_data["agent_name"] = agent.name
        return self.save_increment(task_id, "checkpoint", delta_data)

    def load_checkpoint(self, task_id: str) -> Optional[Dict]:
        """加载检查点"""
        return self.incremental_checkpoint.load_state(task_id)

    def check_degradation(self, metrics: Dict) -> bool:
        """检查是否需要降级"""
        if self.graceful_degradation.should_degrade(metrics):
            self.graceful_degradation.degrade(reason=f"指标异常：{metrics}")
            return True
        return False

    def get_current_config(self) -> Dict:
        """获取当前配置"""
        return self.graceful_degradation.get_config()

    def apply_degradation_to_agent(self, agent: Any):
        """应用降级配置到 Agent"""
        self.graceful_degradation.apply_to_agent(agent)

    def get_status(self) -> Dict:
        """获取整体状态"""
        return {
            "circuit_breaker": "active",
            "agent_pool": self.agent_pool.get_status(),
            "graceful_degradation": {
                "level": self.graceful_degradation.current_level,
                "config": self.graceful_degradation.get_config(),
            },
        }


# ==================== Global Instance ====================

_coordinator: Optional[SelfHealingCoordinator] = None


def get_coordinator(checkpoint_dir: str = "./checkpoints") -> SelfHealingCoordinator:
    """获取自愈协调器（单例）"""
    global _coordinator
    if _coordinator is None:
        _coordinator = SelfHealingCoordinator(checkpoint_dir=checkpoint_dir)
    return _coordinator


def reset_coordinator():
    """重置协调器（用于测试）"""
    global _coordinator
    _coordinator = None
