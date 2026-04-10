"""
最小组件框架核心

架构:
    ResourceRepository (资源仓库)
        ├── 工具仓库
        ├── LLM 仓库
        └── Agent 注册表

    create_agent (创建 Agent)
        └── 从仓库抽取资源 + 需求 → 新 Agent

    Workflow (多 Agent 协作)
        └── 顺序执行多个 Agent
"""

from .tool import BaseTool, ToolResult, ToolRegistry
from .memory import Memory
from .llm import LLM, OpenAILLM, LLMInterface
from .llm_anthropic import AnthropicLLM
from .agent import Agent, AgentInfo, AgentErrorEnhancer
from .resource import ResourceRepository, repo, ToolEntry, LLMEntry, tool, register_llm
from .factory import create_agent, update_prompt, get_agent, list_agents, AgentGenerator


# Workflow - re-export from scheduler layer (for backward compatibility)
# Note: New code should import from scheduler.* directly
def __getattr__(name):
    """Lazy imports for backward compatibility and deprecated modules"""
    if name in ("Workflow", "WorkflowStep"):
        from aegis_agent.swarm.scheduler.workflow import Workflow, WorkflowStep

        return Workflow if name == "Workflow" else WorkflowStep
    if name in ("StepResult", "ResultType"):
        from aegis_agent.swarm.scheduler.workflow_types import StepResult, ResultType

        return StepResult if name == "StepResult" else ResultType
    if name in ("create_workflow", "generate_workflow", "WorkflowGenerator"):
        from aegis_agent.swarm.scheduler.workflow_generator import WorkflowGenerator

        if name == "create_workflow":
            return lambda *a, **k: WorkflowGenerator().create(*a)
        if name == "generate_workflow":
            return lambda *a, **k: WorkflowGenerator().generate(*a)
        return WorkflowGenerator
    # Deprecated: StatelessAgent - lazy import to avoid deprecation warning on import
    if name in ("StatelessAgent", "StatelessAgentManager"):
        from .stateless_agent import StatelessAgent, StatelessAgentManager

        return StatelessAgent if name == "StatelessAgent" else StatelessAgentManager
    # Deprecated: NineLayerEnhancedAgent - lazy import to avoid deprecation warning
    if name == "NineLayerEnhancedAgent":
        from .nine_layer_enhanced_agent import NineLayerEnhancedAgent

        return NineLayerEnhancedAgent
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


# 模块化组件
from .strategies import (
    ExecutionStrategy,
    ExecutionResult,
    DirectStrategy,
    PlanReflectStrategy,
    TreeOfThoughtStrategy,
    StrategyFactory,
)
from .async_adapter import AsyncAgentAdapter

# 调试支持 (moved to dev/)
from aegis_agent.dev.debug import (
    enable_debug,
    disable_debug,
    get_debug_summary,
    print_debug_summary,
    DebugTracker,
    tracker,
)

# 业务流程跟踪 (moved to dev/)
from aegis_agent.dev.flow_tracer import (
    FlowTracer,
    FlowEventType,
    flow_tracer,
    enable_flow_trace,
    disable_flow_trace,
    print_current_flow,
    get_flow_summary as get_flow_trace_summary,
)

# 增强功能 (已合并到 Memory)
from .memory import Memory, Experience, EnhancedMemory  # 向后兼容别名
from .reasoning_modes import TreeOfThought, ReflectionLoop
from .skill_learning import SkillLibrary, Skill
from .agent_enhanced import EnhancedAgent
from .layered_agent import LayeredAgent, create_layered_agent
from .cached_strategy_router import CachedStrategyRouter, create_cached_strategy_router

# 自愈系统
from .resilience.self_healing import (
    ExceptionDiagnoser,
    AgentRegenerator,
    TaskResumer,
    CircuitBreaker,
    FallbackProvider,
    MemoryCompactor,
    AgentPool,
    IncrementalCheckpointManager,
    GracefulDegradation,
    SelfHealingCoordinator,
    ExceptionType,
    RecoveryStrategy,
    ExceptionReport,
    RecoveryResult,
    ExecutionCheckpoint,
    CircuitState,
    CircuitBreakerConfig,
)

# 路径选择器
from .processing_path_selector import (
    ProcessingPath,
    ProcessingPathSelector,
    PathSelectionConfig,
    create_default_selector,
    create_selector_with_config,
)

# 多上下文空间
from .context_space import (
    ContextSpace,
    ContextLevel,
    ContextCache,
    ContextManager,
    UserContext,
    SessionContext,
    TaskContext,
    AgentContext,
    AgentConfig,
    AgentContextFactory,
    MemoryMode,
)

# Agent Pool (uses StatelessAgent internally)
from .agent_pool import (
    StatelessAgentPool,
    ContextTemplatePool,
    ParallelAgentExecutor,
)

# Connection Pool
from .connection_pool import (
    ConnectionPoolManager,
    ThreePoolCoordinator,
    get_connection_pool,
)

# Async Parallel Executor
from .async_parallel_executor import (
    AsyncParallelAgentExecutor,
    AsyncTaskResult,
    run_parallel_agents,
)

# System Prompt Cache
from .llm import SystemPromptCache, get_system_prompt_cache

# Efficient Execution
from .intent_router import IntentRouter, IntentResult
from .efficient_strategy import EfficientPlanStrategy

__all__ = [
    # 核心组件
    "BaseTool",
    "ToolResult",
    "ToolRegistry",
    "Memory",
    "LLMInterface",
    "OpenAILLM",
    "AnthropicLLM",
    "Agent",
    "AgentInfo",
    "AgentErrorEnhancer",
    # 策略模式
    "ExecutionStrategy",
    "ExecutionResult",
    "DirectStrategy",
    "PlanReflectStrategy",
    "TreeOfThoughtStrategy",
    "StrategyFactory",
    # 异步适配
    "AsyncAgentAdapter",
    # 资源仓库
    "ResourceRepository",
    "repo",
    "ToolEntry",
    "LLMEntry",
    "tool",
    "register_llm",
    # Agent 创建
    "create_agent",
    "update_prompt",
    "get_agent",
    "list_agents",
    "AgentGenerator",
    "EnhancedAgent",
    "LayeredAgent",
    "create_layered_agent",
    "CachedStrategyRouter",
    "create_cached_strategy_router",
    # Workflow
    "Workflow",
    "WorkflowStep",
    "StepResult",
    "ResultType",
    "create_workflow",
    "generate_workflow",
    "WorkflowGenerator",
    # 增强功能 (阶段 1)
    "EnhancedMemory",
    "Experience",
    "TreeOfThought",
    "ReflectionLoop",
    "SkillLibrary",
    "Skill",
    # 路径选择器
    "ProcessingPath",
    "ProcessingPathSelector",
    "PathSelectionConfig",
    "create_default_selector",
    "create_selector_with_config",
    # 调试支持
    "enable_debug",
    "disable_debug",
    "get_debug_summary",
    "print_debug_summary",
    "DebugTracker",
    "tracker",
    # 业务流程跟踪
    "FlowTracer",
    "FlowEventType",
    "flow_tracer",
    "enable_flow_trace",
    "disable_flow_trace",
    "print_current_flow",
    "get_flow_trace_summary",
    # 多上下文空间
    "ContextSpace",
    "ContextLevel",
    "ContextCache",
    "ContextManager",
    "UserContext",
    "SessionContext",
    "TaskContext",
    "AgentContext",
    "AgentConfig",
    "AgentContextFactory",
    "MemoryMode",
    # 无状态 Agent
    "StatelessAgent",
    "StatelessAgentManager",
    # Agent Pool
    "StatelessAgentPool",
    "ContextTemplatePool",
    "ParallelAgentExecutor",
    # Connection Pool
    "ConnectionPoolManager",
    "ThreePoolCoordinator",
    "get_connection_pool",
    # Async Parallel Executor
    "AsyncParallelAgentExecutor",
    "AsyncTaskResult",
    "run_parallel_agents",
    # System Prompt Cache
    "SystemPromptCache",
    "get_system_prompt_cache",
    # Efficient Execution
    "IntentRouter",
    "IntentResult",
    "EfficientPlanStrategy",
]
