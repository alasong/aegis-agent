"""
Security Module - 安全组件

包含：
- script_security: 脀箱执行与安全审计
- fact_checker: 事实检查器
"""

from simple_agent.security.script_security import (
    SecurityLevel,
    PermissionLevel,
    SecurityConfig,
    AuditEntry,
    AuditLogger,
    AuditResult,
    SecurityAuditor,
    SandboxResult,
    SandboxExecutor,
    PythonSandbox,
    SecurityError,
    ExecutionError,
    SandboxEscapeError,
    quick_audit,
    safe_execute,
    audit_file,
)

from simple_agent.security.fact_checker import (
    FactType,
    VerificationStatus,
    FactClaim,
    FactCheckReport,
    FactChecker,
    create_fact_checker,
)

__all__ = [
    # script_security
    "SecurityLevel",
    "PermissionLevel",
    "SecurityConfig",
    "AuditEntry",
    "AuditLogger",
    "AuditResult",
    "SecurityAuditor",
    "SandboxResult",
    "SandboxExecutor",
    "PythonSandbox",
    "SecurityError",
    "ExecutionError",
    "SandboxEscapeError",
    "quick_audit",
    "safe_execute",
    "audit_file",
    # fact_checker
    "FactType",
    "VerificationStatus",
    "FactClaim",
    "FactCheckReport",
    "FactChecker",
    "create_fact_checker",
]