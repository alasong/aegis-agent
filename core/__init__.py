"""
Core package re-export for backward compatibility
"""

# Re-export self-healing components from the actual location
from simple_agent.core.resilience.self_healing import (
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
