"""
Quality Assurance Layer - 质量保障层

包含:
- 质量检查器 (QualityChecker)
- 反馈评估器 (FeedbackEvaluator)
- 代码质量门禁 (CodeQualityGate)
"""

from simple_agent.swarm.quality.checker import (
    QualityChecker,
    QualityReport,
    CheckResult,
    create_checker,
)

from simple_agent.swarm.quality.evaluator import (
    FeedbackEvaluator,
    FeedbackQuality,
    FeedbackAnalysis,
    create_evaluator,
)

from simple_agent.swarm.quality.code_quality_gate import (
    CodeQualityGate,
    TaskType,
    check_code,
    quick_check,
)

__all__ = [
    # Quality Checker
    "QualityChecker",
    "QualityReport",
    "CheckResult",
    "create_checker",
    # Feedback Evaluator
    "FeedbackEvaluator",
    "FeedbackQuality",
    "FeedbackAnalysis",
    "create_evaluator",
    # Code Quality Gate
    "CodeQualityGate",
    "TaskType",
    "check_code",
    "quick_check",
]
