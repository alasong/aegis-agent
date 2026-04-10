"""
Self-Healing System - 统一的自愈系统

Split into:
- coordinator.py: SelfHealingCoordinator, ExceptionDiagnoser, AgentRegenerator
- strategies.py: RecoveryStrategy, CircuitBreaker, FallbackProvider, MemoryCompactor, AgentPool, GracefulDegradation
- checkpoint.py: ExecutionCheckpoint, TaskResumer, IncrementalCheckpointManager

All names are re-exported here for backward compatibility.
"""

from .coordinator import (
    SelfHealingCoordinator,
    ExceptionDiagnoser,
    AgentRegenerator,
    ExceptionType,
    ExceptionReport,
    get_coordinator,
    reset_coordinator,
)

from .strategies import (
    RecoveryStrategy,
    RecoveryResult,
    CircuitState,
    CircuitBreakerConfig,
    CircuitBreaker,
    FallbackStrategy,
    FallbackResult,
    FallbackProvider,
    MemorySummary,
    MemoryCompactor,
    AgentInstance,
    AgentPool,
    GracefulDegradation,
)

from .checkpoint import (
    ExecutionCheckpoint,
    TaskResumer,
    IncrementalState,
    IncrementalCheckpointManager,
)

__all__ = [
    # Coordinator
    "SelfHealingCoordinator",
    "ExceptionDiagnoser",
    "AgentRegenerator",
    "ExceptionType",
    "ExceptionReport",
    "get_coordinator",
    "reset_coordinator",
    # Strategies
    "RecoveryStrategy",
    "RecoveryResult",
    "CircuitState",
    "CircuitBreakerConfig",
    "CircuitBreaker",
    "FallbackStrategy",
    "FallbackResult",
    "FallbackProvider",
    "MemorySummary",
    "MemoryCompactor",
    "AgentInstance",
    "AgentPool",
    "GracefulDegradation",
    # Checkpoint
    "ExecutionCheckpoint",
    "TaskResumer",
    "IncrementalState",
    "IncrementalCheckpointManager",
]
