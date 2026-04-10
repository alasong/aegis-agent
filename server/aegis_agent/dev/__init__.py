"""
开发工具模块 - 提供调试和流程跟踪功能

包含:
- DebugTracker: Agent 和 Workflow 执行跟踪
- FlowTracer: 业务流程可视化跟踪
- GitWorktreeManager: Git Worktree 管理
- DevEnvironmentSetup: 开发环境配置
- DevWorkflowRunner: 开发流程自动化
- Agent Tools: GitWorktreeTool, DevEnvironmentTool, DevWorkflowTool, CodeReviewTool
"""

from .debug import (
    # 数据类
    AgentExecutionRecord,
    WorkflowStepRecord,
    WorkflowExecutionRecord,
    # 跟踪器
    DebugTracker,
    DebugTracer,
    TraceEventType,
    TraceEvent,
    # 全局实例和函数
    tracker,
    enable_debug,
    disable_debug,
    get_debug_summary,
    print_debug_summary,
    create_debug_tracer,
)

from .flow_tracer import (
    # 数据类
    FlowEvent,
    FlowRecord,
    # 跟踪器
    FlowTracer,
    FlowEventType,
    # 全局实例和函数
    flow_tracer,
    enable_flow_trace,
    disable_flow_trace,
    print_current_flow,
    get_flow_summary,
)

from .git_worktree import (
    GitWorktreeManager,
    WorktreeInfo,
    get_worktree_manager,
    reset_worktree_manager,
)

from .environment_setup import (
    DevEnvironmentSetup,
    ProjectInitializer,
    EnvironmentInfo,
    SetupResult,
    LanguageType,
    get_environment_setup,
    get_project_initializer,
)

from .workflow import (
    DevWorkflowRunner,
    WorkflowResult,
    CheckResult,
    CheckStatus,
    get_workflow_runner,
)

from .tools import (
    GitWorktreeTool,
    DevEnvironmentTool,
    DevWorkflowTool,
    CodeReviewTool,
)

__all__ = [
    # debug.py exports
    "AgentExecutionRecord",
    "WorkflowStepRecord",
    "WorkflowExecutionRecord",
    "DebugTracker",
    "DebugTracer",
    "TraceEventType",
    "TraceEvent",
    "tracker",
    "enable_debug",
    "disable_debug",
    "get_debug_summary",
    "print_debug_summary",
    "create_debug_tracer",
    # flow_tracer.py exports
    "FlowEvent",
    "FlowRecord",
    "FlowTracer",
    "FlowEventType",
    "flow_tracer",
    "enable_flow_trace",
    "disable_flow_trace",
    "print_current_flow",
    "get_flow_summary",
    # git_worktree.py exports
    "GitWorktreeManager",
    "WorktreeInfo",
    "get_worktree_manager",
    "reset_worktree_manager",
    # environment_setup.py exports
    "DevEnvironmentSetup",
    "ProjectInitializer",
    "EnvironmentInfo",
    "SetupResult",
    "LanguageType",
    "get_environment_setup",
    "get_project_initializer",
    # workflow.py exports
    "DevWorkflowRunner",
    "WorkflowResult",
    "CheckResult",
    "CheckStatus",
    "get_workflow_runner",
    # tools.py exports
    "GitWorktreeTool",
    "DevEnvironmentTool",
    "DevWorkflowTool",
    "CodeReviewTool",
]