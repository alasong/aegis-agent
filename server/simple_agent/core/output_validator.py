"""
OutputValidator - 输出验证器

强制 Schema 约束，验证输出格式和内容
"""

from typing import Dict, Any, Optional, List
from dataclasses import dataclass
import re
import json


@dataclass
class ValidationResult:
    """验证结果"""
    valid: bool
    errors: List[str]
    warnings: List[str]
    score: float  # 质量分数 0-1


class OutputSchema:
    """输出 Schema 定义"""

    # 标准输出结构
    STANDARD_SCHEMA = {
        "required_sections": [
            "核心结论",
            "详细分析",
            "来源引用",
            "置信度标注"
        ],
        "optional_sections": [
            "数据/证据",
            "不确定/存疑点",
            "验证建议"
        ]
    }

    # 事实查询 Schema
    FACT_SCHEMA = {
        "required_sections": [
            "答案",
            "来源",
            "时间"
        ],
        "must_have_citations": True
    }

    # 代码输出 Schema
    CODE_SCHEMA = {
        "required_sections": [
            "代码",
            "说明"
        ],
        "must_have_code_block": True
    }


class OutputValidator:
    """输出验证器"""

    def __init__(self, schema: Dict = None, strict: bool = False):
        """
        Args:
            schema: 输出 Schema
            strict: 是否严格模式（严格模式下警告也视为错误）
        """
        self.schema = schema or OutputSchema.STANDARD_SCHEMA
        self.strict = strict

    def validate(self, output: str) -> ValidationResult:
        """
        验证输出

        Args:
            output: 输出文本

        Returns:
            ValidationResult: 验证结果
        """
        errors = []
        warnings = []
        score = 1.0

        # 1. 检查必需部分
        required = self.schema.get("required_sections", [])
        for section in required:
            if section not in output:
                errors.append(f"缺少必需部分: {section}")
                score -= 0.2

        # 2. 检查来源引用
        if self.schema.get("must_have_citations"):
            if not self._has_citations(output):
                errors.append("缺少来源引用")
                score -= 0.3

        # 3. 检查代码块
        if self.schema.get("must_have_code_block"):
            if not self._has_code_block(output):
                errors.append("缺少代码块")
                score -= 0.2

        # 4. 检查置信度标注
        if not self._has_confidence(output):
            warnings.append("缺少置信度标注")
            score -= 0.1

        # 5. 检查时间戳
        if not self._has_timestamp(output):
            warnings.append("缺少时间标注")
            score -= 0.05

        # 6. 检查格式问题
        format_issues = self._check_format(output)
        warnings.extend(format_issues)

        # 7. 检查幻觉风险
        hallucination_risks = self._check_hallucination_risks(output)
        warnings.extend(hallucination_risks)

        # 计算最终分数
        score = max(0.0, min(1.0, score))

        # 严格模式
        if self.strict and warnings:
            errors.extend(warnings)

        return ValidationResult(
            valid=len(errors) == 0 and (not self.strict or len(warnings) == 0),
            errors=errors,
            warnings=warnings,
            score=score
        )

    def _has_citations(self, output: str) -> bool:
        """检查是否有来源引用"""
        patterns = [
            r'\[来源:',
            r'\[source:',
            r'https?://',
            r'来源\*\*:',
        ]
        return any(re.search(p, output, re.IGNORECASE) for p in patterns)

    def _has_code_block(self, output: str) -> bool:
        """检查是否有代码块"""
        return '```' in output

    def _has_confidence(self, output: str) -> bool:
        """检查是否有置信度标注"""
        patterns = [
            r'置信度.*\d+%',
            r'confidence.*\d+%',
        ]
        return any(re.search(p, output, re.IGNORECASE) for p in patterns)

    def _has_timestamp(self, output: str) -> bool:
        """检查是否有时间标注"""
        patterns = [
            r'\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?',
            r'截至.*\d{4}',
        ]
        return any(re.search(p, output) for p in patterns)

    def _check_format(self, output: str) -> List[str]:
        """检查格式问题"""
        issues = []

        # 检查过长的段落
        paragraphs = output.split('\n\n')
        for i, para in enumerate(paragraphs):
            if len(para) > 1000:
                issues.append(f"段落{i+1}过长 ({len(para)}字符)，建议分段")

        # 检查列表格式
        if '-' in output and not re.search(r'^\s*- ', output, re.MULTILINE):
            issues.append("列表格式不规范")

        return issues

    def _check_hallucination_risks(self, output: str) -> List[str]:
        """检查幻觉风险"""
        risks = []

        # 检查绝对化表述
        absolute_patterns = [
            r'一定',
            r'肯定',
            r'绝对',
            r'百分之百',
        ]
        for pattern in absolute_patterns:
            if re.search(pattern, output):
                risks.append(f"发现绝对化表述: {pattern}，建议添加不确定性声明")

        # 检查无来源的数据
        data_pattern = r'\d+(?:\.\d+)?(?:%|亿|万|个)'
        if re.search(data_pattern, output) and not self._has_citations(output):
            risks.append("包含数据但缺少来源引用")

        return risks

    def enforce_schema(self, output: str) -> str:
        """
        强制应用 Schema，补充缺失部分

        Args:
            output: 原始输出

        Returns:
            str: 补充后的输出
        """
        result = self.validate(output)

        if result.valid:
            return output

        # 补充缺失部分
        additions = []

        if not self._has_confidence(output):
            additions.append("\n\n---\n**置信度**: 需要评估")

        if not self._has_timestamp(output):
            from datetime import datetime
            additions.append(f"\n**时间**: {datetime.now().strftime('%Y-%m-%d')}")

        if result.warnings:
            additions.append(f"\n\n**质量提示**: {', '.join(result.warnings)}")

        return output + ''.join(additions)


def validate_output(output: str, schema_type: str = "standard") -> ValidationResult:
    """
    便捷函数：验证输出

    Args:
        output: 输出文本
        schema_type: Schema 类型 (standard/fact/code)

    Returns:
        ValidationResult: 验证结果
    """
    schemas = {
        "standard": OutputSchema.STANDARD_SCHEMA,
        "fact": OutputSchema.FACT_SCHEMA,
        "code": OutputSchema.CODE_SCHEMA
    }

    schema = schemas.get(schema_type, OutputSchema.STANDARD_SCHEMA)
    validator = OutputValidator(schema)
    return validator.validate(output)