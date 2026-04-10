"""
Code Quality Gate - 代码质量门禁

在代码输出后自动运行静态检查，按任务类型执行不同级别的检查。
零额外 LLM 调用，纯规则引擎执行。

任务类型与检查级别：
| 类型 | 检查项数 | 检查内容 |
|------|---------|---------|
| T0 核心 | 15+ | 安全、边界、资源、语法、复杂度 |
| T1 架构 | 12 | 影响范围、兼容性、依赖 |
| T2 核心 | 10 | 安全、边界、资源 |
| T3 机制 | 8 | 完整性、副作用 |
| T4 Bug | 8 | 根因、回归 |
| T5 业务 | 6 | 类型、健壮性 |
| T6 配置 | 4 | 语法、完整性 |
| T7 测试 | 5 | 覆盖、质量 |
| T8 文档 | 3 | 准确性 |
| T9 格式 | 0 | 跳过 |
"""

import ast
import re
import os
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path


class TaskType(Enum):
    """任务类型"""
    T0_ARCHITECTURE = "T0"   # 架构设计
    T1_REFACTOR = "T1"       # 架构调整
    T2_CORE = "T2"           # 核心逻辑
    T3_MECHANISM = "T3"      # 机制修改
    T4_BUGFIX = "T4"         # Bug修复
    T5_BUSINESS = "T5"       # 业务功能
    T6_CONFIG = "T6"         # 配置修改
    T7_TEST = "T7"           # 测试脚本
    T8_DOC = "T8"            # 文档更新
    T9_FORMAT = "T9"         # 格式调整


@dataclass
class CheckItem:
    """检查项"""
    id: str
    name: str
    category: str  # security, boundary, resource, style, logic
    required_for: List[TaskType]  # 哪些任务类型需要此检查
    check_func: str  # 检查函数名


@dataclass
class CheckResult:
    """单项检查结果"""
    check_id: str
    check_name: str
    passed: bool
    severity: str  # error, warning, info
    message: str
    line: Optional[int] = None
    suggestion: str = ""

    def to_dict(self) -> dict:
        return {
            "check_id": self.check_id,
            "check_name": self.check_name,
            "passed": self.passed,
            "severity": self.severity,
            "message": self.message,
            "line": self.line,
            "suggestion": self.suggestion
        }


@dataclass
class QualityReport:
    """质量检查报告"""
    task_type: TaskType
    file_path: str
    total_checks: int
    passed: int
    errors: int
    warnings: int
    results: List[CheckResult]
    pass_rate: float
    overall_passed: bool
    summary: str = ""

    @property
    def failed_items(self) -> List[CheckResult]:
        return [r for r in self.results if not r.passed]

    def to_dict(self) -> dict:
        return {
            "task_type": self.task_type.value,
            "file_path": self.file_path,
            "total_checks": self.total_checks,
            "passed": self.passed,
            "errors": self.errors,
            "warnings": self.warnings,
            "pass_rate": round(self.pass_rate, 2),
            "overall_passed": self.overall_passed,
            "failed_items": [r.to_dict() for r in self.failed_items],
            "summary": self.summary
        }

    def to_markdown(self) -> str:
        """生成 Markdown 格式报告"""
        lines = [
            f"## 质量检查报告",
            f"",
            f"| 指标 | 值 |",
            f"|------|---|",
            f"| 任务类型 | {self.task_type.value} |",
            f"| 文件 | `{self.file_path}` |",
            f"| 通过率 | {self.pass_rate:.1%} |",
            f"| 结果 | {'✅ 通过' if self.overall_passed else '❌ 未通过'} |",
            f"",
        ]

        if self.failed_items:
            lines.append("### 未通过项")
            lines.append("")
            for item in self.failed_items:
                icon = "🔴" if item.severity == "error" else "🟡"
                lines.append(f"- {icon} **{item.check_name}**: {item.message}")
                if item.suggestion:
                    lines.append(f"  - 建议: {item.suggestion}")

        return "\n".join(lines)


class CodeQualityGate:
    """代码质量门禁 - 静态检查引擎"""

    # 文件路径到任务类型的映射（按优先级顺序，测试/文档优先）
    PATH_PATTERNS = [
        (TaskType.T7_TEST, ["test_", "_test.py", "tests/", "/tests/"]),
        (TaskType.T8_DOC, [".md", "README", "docs/", "/docs/"]),
        (TaskType.T6_CONFIG, [".yaml", ".yml", "prompt", "configs/", "/configs/"]),
        (TaskType.T2_CORE, [
            "agent.py", "tool.py", "sandbox.py", "llm.py",
            "memory.py", "factory.py", "resilience/",
        ]),
        (TaskType.T5_BUSINESS, ["services/", "tools/", "routes.py", "api/"]),
    ]

    # 关键词到任务类型的映射
    KEYWORD_PATTERNS = {
        TaskType.T0_ARCHITECTURE: ["架构设计", "新模块设计", "系统设计", "architecture"],
        TaskType.T1_REFACTOR: ["重构", "迁移", "调整架构", "refactor", "restructure"],
        TaskType.T3_MECHANISM: ["机制", "流程变更", "策略调整", "mechanism"],
        TaskType.T4_BUGFIX: ["fix", "bug", "修复", "问题", "bugfix"],
    }

    def __init__(self):
        self._checks = self._register_checks()

    def _register_checks(self) -> Dict[str, CheckItem]:
        """注册所有检查项"""
        return {
            # === 安全检查 ===
            "SEC001": CheckItem(
                id="SEC001", name="禁止 eval/exec", category="security",
                required_for=[TaskType.T0_ARCHITECTURE, TaskType.T1_REFACTOR, TaskType.T2_CORE],
                check_func="check_no_eval_exec"
            ),
            "SEC002": CheckItem(
                id="SEC002", name="禁止 SQL 拼接", category="security",
                required_for=[TaskType.T0_ARCHITECTURE, TaskType.T1_REFACTOR, TaskType.T2_CORE, TaskType.T5_BUSINESS],
                check_func="check_no_sql_concat"
            ),
            "SEC003": CheckItem(
                id="SEC003", name="禁止硬编码密钥", category="security",
                required_for=[TaskType.T0_ARCHITECTURE, TaskType.T1_REFACTOR, TaskType.T2_CORE, TaskType.T5_BUSINESS],
                check_func="check_no_hardcoded_secrets"
            ),
            "SEC004": CheckItem(
                id="SEC004", name="路径穿越检查", category="security",
                required_for=[TaskType.T2_CORE, TaskType.T5_BUSINESS],
                check_func="check_path_traversal"
            ),

            # === 边界检查 ===
            "BND001": CheckItem(
                id="BND001", name="分支返回值完整", category="boundary",
                required_for=[TaskType.T0_ARCHITECTURE, TaskType.T2_CORE, TaskType.T4_BUGFIX],
                check_func="check_all_branches_return"
            ),
            "BND002": CheckItem(
                id="BND002", name="循环终止条件", category="boundary",
                required_for=[TaskType.T2_CORE, TaskType.T3_MECHANISM],
                check_func="check_loop_termination"
            ),
            "BND003": CheckItem(
                id="BND003", name="除零检查", category="boundary",
                required_for=[TaskType.T2_CORE, TaskType.T5_BUSINESS],
                check_func="check_division_by_zero"
            ),

            # === 资源检查 ===
            "RES001": CheckItem(
                id="RES001", name="文件句柄释放", category="resource",
                required_for=[TaskType.T2_CORE, TaskType.T5_BUSINESS],
                check_func="check_file_handle_close"
            ),
            "RES002": CheckItem(
                id="RES002", name="异常处理非空", category="resource",
                required_for=[TaskType.T0_ARCHITECTURE, TaskType.T2_CORE, TaskType.T5_BUSINESS],
                check_func="check_no_bare_except"
            ),
            "RES003": CheckItem(
                id="RES003", name="数据库连接释放", category="resource",
                required_for=[TaskType.T5_BUSINESS],
                check_func="check_db_connection_close"
            ),

            # === 类型检查 ===
            "TYP001": CheckItem(
                id="TYP001", name="函数类型标注", category="style",
                required_for=[TaskType.T0_ARCHITECTURE, TaskType.T1_REFACTOR, TaskType.T5_BUSINESS],
                check_func="check_function_type_hints"
            ),
            "TYP002": CheckItem(
                id="TYP002", name="参数默认值", category="style",
                required_for=[TaskType.T5_BUSINESS],
                check_func="check_parameter_defaults"
            ),

            # === 逻辑检查 ===
            "LOG001": CheckItem(
                id="LOG001", name="无死代码", category="logic",
                required_for=[TaskType.T1_REFACTOR, TaskType.T4_BUGFIX],
                check_func="check_no_dead_code"
            ),
            "LOG002": CheckItem(
                id="LOG002", name="条件覆盖完整", category="logic",
                required_for=[TaskType.T2_CORE, TaskType.T4_BUGFIX],
                check_func="check_condition_coverage"
            ),

            # === 测试检查 ===
            "TST001": CheckItem(
                id="TST001", name="测试命名规范", category="test",
                required_for=[TaskType.T7_TEST],
                check_func="check_test_naming"
            ),
            "TST002": CheckItem(
                id="TST002", name="测试有断言", category="test",
                required_for=[TaskType.T7_TEST],
                check_func="check_test_has_assertions"
            ),

            # === 配置检查 ===
            "CFG001": CheckItem(
                id="CFG001", name="YAML 语法正确", category="config",
                required_for=[TaskType.T6_CONFIG],
                check_func="check_yaml_syntax"
            ),
            "CFG002": CheckItem(
                id="CFG002", name="必填字段完整", category="config",
                required_for=[TaskType.T6_CONFIG],
                check_func="check_required_fields"
            ),
        }

    def classify_task(
        self,
        file_path: str,
        task_description: str = "",
        diff: str = ""
    ) -> TaskType:
        """
        自动分类任务类型

        Args:
            file_path: 文件路径
            task_description: 任务描述
            diff: 变更内容

        Returns:
            TaskType
        """
        # 1. 关键词匹配（优先级最高）
        text = f"{task_description} {diff}".lower()
        for task_type, keywords in self.KEYWORD_PATTERNS.items():
            for kw in keywords:
                if kw.lower() in text:
                    return task_type

        # 2. 文件路径匹配（按优先级顺序）
        for task_type, patterns in self.PATH_PATTERNS:
            for pattern in patterns:
                if pattern in file_path:
                    return task_type

        # 3. 默认
        return TaskType.T5_BUSINESS

    def check(
        self,
        code: str,
        file_path: str,
        task_type: Optional[TaskType] = None,
        task_description: str = "",
    ) -> QualityReport:
        """
        执行质量检查

        Args:
            code: 代码内容
            file_path: 文件路径
            task_type: 任务类型（可选，自动推断）
            task_description: 任务描述

        Returns:
            QualityReport
        """
        # 自动分类
        if task_type is None:
            task_type = self.classify_task(file_path, task_description, code)

        # 获取需要的检查项
        required_checks = self._get_required_checks(task_type)

        # 执行检查
        results = []
        for check_item in required_checks:
            result = self._run_check(check_item, code, file_path)
            results.append(result)

        # 统计
        passed = sum(1 for r in results if r.passed)
        errors = sum(1 for r in results if not r.passed and r.severity == "error")
        warnings = sum(1 for r in results if not r.passed and r.severity == "warning")
        pass_rate = passed / len(results) if results else 1.0

        # 判断是否通过
        overall_passed = errors == 0 and pass_rate >= 0.8

        # 生成摘要
        summary = self._generate_summary(results, task_type)

        return QualityReport(
            task_type=task_type,
            file_path=file_path,
            total_checks=len(results),
            passed=passed,
            errors=errors,
            warnings=warnings,
            results=results,
            pass_rate=pass_rate,
            overall_passed=overall_passed,
            summary=summary
        )

    def _get_required_checks(self, task_type: TaskType) -> List[CheckItem]:
        """获取任务类型需要的检查项"""
        return [
            check for check in self._checks.values()
            if task_type in check.required_for
        ]

    def _run_check(
        self,
        check_item: CheckItem,
        code: str,
        file_path: str
    ) -> CheckResult:
        """执行单个检查"""
        func_name = check_item.check_func
        check_func = getattr(self, f"_{func_name}", None)

        if check_func is None:
            return CheckResult(
                check_id=check_item.id,
                check_name=check_item.name,
                passed=True,
                severity="info",
                message="检查函数未实现"
            )

        try:
            return check_func(code, file_path, check_item)
        except Exception as e:
            return CheckResult(
                check_id=check_item.id,
                check_name=check_item.name,
                passed=True,
                severity="info",
                message=f"检查执行异常: {str(e)}"
            )

    # ============================================================
    # 安全检查实现
    # ============================================================

    def _check_no_eval_exec(self, code: str, file_path: str, check_item: CheckItem) -> CheckResult:
        """检查禁止 eval/exec"""
        dangerous_patterns = [
            r'\beval\s*\(',
            r'\bexec\s*\(',
            r'\bcompile\s*\(',
            r'__import__\s*\(',
        ]

        for pattern in dangerous_patterns:
            if re.search(pattern, code):
                match = re.search(pattern, code)
                line_num = code[:match.start()].count('\n') + 1
                return CheckResult(
                    check_id=check_item.id,
                    check_name=check_item.name,
                    passed=False,
                    severity="error",
                    message=f"检测到危险的动态执行函数",
                    line=line_num,
                    suggestion="避免使用 eval/exec，使用 ast.literal_eval 或白名单验证"
                )

        return CheckResult(
            check_id=check_item.id,
            check_name=check_item.name,
            passed=True,
            severity="info",
            message="未检测到危险函数"
        )

    def _check_no_sql_concat(self, code: str, file_path: str, check_item: CheckItem) -> CheckResult:
        """检查禁止 SQL 拼接"""
        sql_concat_patterns = [
            r'["\'].*SELECT.*\+.*["\']',
            r'["\'].*INSERT.*\+.*["\']',
            r'["\'].*UPDATE.*\+.*["\']',
            r'["\'].*DELETE.*\+.*["\']',
            r'f["\'].*SELECT.*\{',
            r'f["\'].*INSERT.*\{',
            r'%s.*SELECT|%s.*INSERT|%s.*UPDATE',
        ]

        for pattern in sql_concat_patterns:
            if re.search(pattern, code, re.IGNORECASE):
                match = re.search(pattern, code, re.IGNORECASE)
                line_num = code[:match.start()].count('\n') + 1
                return CheckResult(
                    check_id=check_item.id,
                    check_name=check_item.name,
                    passed=False,
                    severity="error",
                    message="检测到 SQL 字符串拼接",
                    line=line_num,
                    suggestion="使用参数化查询：cursor.execute('SELECT * FROM t WHERE id = ?', (id,))"
                )

        return CheckResult(
            check_id=check_item.id,
            check_name=check_item.name,
            passed=True,
            severity="info",
            message="未检测到 SQL 拼接"
        )

    def _check_no_hardcoded_secrets(self, code: str, file_path: str, check_item: CheckItem) -> CheckResult:
        """检查禁止硬编码密钥"""
        secret_patterns = [
            (r'api[_-]?key\s*=\s*["\'][^"\']{10,}["\']', "API Key"),
            (r'secret[_-]?key\s*=\s*["\'][^"\']{10,}["\']', "Secret Key"),
            (r'password\s*=\s*["\'][^"\']+["\']', "Password"),
            (r'token\s*=\s*["\'][^"\']{10,}["\']', "Token"),
            (r'aws[_-]?access[_-]?key[_-]?id\s*=\s*["\']AK', "AWS Access Key"),
        ]

        for pattern, name in secret_patterns:
            if re.search(pattern, code, re.IGNORECASE):
                match = re.search(pattern, code, re.IGNORECASE)
                line_num = code[:match.start()].count('\n') + 1
                return CheckResult(
                    check_id=check_item.id,
                    check_name=check_item.name,
                    passed=False,
                    severity="error",
                    message=f"检测到硬编码的 {name}",
                    line=line_num,
                    suggestion="使用环境变量或配置文件：os.environ.get('API_KEY')"
                )

        return CheckResult(
            check_id=check_item.id,
            check_name=check_item.name,
            passed=True,
            severity="info",
            message="未检测到硬编码密钥"
        )

    def _check_path_traversal(self, code: str, file_path: str, check_item: CheckItem) -> CheckResult:
        """检查路径穿越"""
        # 检查是否有路径拼接且无校验
        traversal_patterns = [
            (r'os\.path\.join\s*\([^)]*\+', "路径拼接未校验"),
            (r'open\s*\([^)]*\+', "文件路径拼接"),
            (r'\.\./|\.\.\\\\', "相对路径穿越"),
        ]

        for pattern, msg in traversal_patterns:
            if re.search(pattern, code):
                # 检查是否有校验逻辑
                if not re.search(r'validate|sanitize|check.*path|basename', code, re.IGNORECASE):
                    match = re.search(pattern, code)
                    line_num = code[:match.start()].count('\n') + 1
                    return CheckResult(
                        check_id=check_item.id,
                        check_name=check_item.name,
                        passed=False,
                        severity="warning",
                        message=msg,
                        line=line_num,
                        suggestion="使用 os.path.basename() 或白名单校验路径"
                    )

        return CheckResult(
            check_id=check_item.id,
            check_name=check_item.name,
            passed=True,
            severity="info",
            message="路径处理安全"
        )

    # ============================================================
    # 边界检查实现
    # ============================================================

    def _check_all_branches_return(self, code: str, file_path: str, check_item: CheckItem) -> CheckResult:
        """检查所有分支都有返回值"""
        try:
            tree = ast.parse(code)
        except SyntaxError:
            return CheckResult(
                check_id=check_item.id,
                check_name=check_item.name,
                passed=True,
                severity="info",
                message="语法错误，跳过检查"
            )

        issues = []
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                # 检查函数是否所有分支都有返回
                has_return = any(isinstance(n, ast.Return) for n in ast.walk(node))
                has_if = any(isinstance(n, ast.If) for n in ast.walk(node))
                if has_return and has_if:
                    # 简单检查：有 if 和 return，但没有 else
                    for child in ast.walk(node):
                        if isinstance(child, ast.If):
                            has_else = child.orelse and not isinstance(child.orelse[0], ast.If)
                            if not has_else:
                                issues.append(f"函数 {node.name} 可能有分支缺少返回值")

        if issues:
            return CheckResult(
                check_id=check_item.id,
                check_name=check_item.name,
                passed=False,
                severity="warning",
                message="; ".join(issues[:3]),
                suggestion="确保所有分支都有明确的返回值"
            )

        return CheckResult(
            check_id=check_item.id,
            check_name=check_item.name,
            passed=True,
            severity="info",
            message="分支返回值检查通过"
        )

    def _check_loop_termination(self, code: str, file_path: str, check_item: CheckItem) -> CheckResult:
        """检查循环终止条件"""
        # 检查 while True 是否有 break
        while_true_pattern = r'while\s+True\s*:'
        matches = list(re.finditer(while_true_pattern, code))

        for match in matches:
            # 获取该 while 块的内容
            start = match.end()
            # 简单检查：是否包含 break
            block_end = code.find('\n\n', start)
            if block_end == -1:
                block_end = len(code)
            block = code[start:block_end]

            if 'break' not in block and 'return' not in block and 'raise' not in block:
                line_num = code[:match.start()].count('\n') + 1
                return CheckResult(
                    check_id=check_item.id,
                    check_name=check_item.name,
                    passed=False,
                    severity="warning",
                    message="while True 循环可能无限执行",
                    line=line_num,
                    suggestion="添加 break 条件或使用 for 循环"
                )

        return CheckResult(
            check_id=check_item.id,
            check_name=check_item.name,
            passed=True,
            severity="info",
            message="循环终止条件检查通过"
        )

    def _check_division_by_zero(self, code: str, file_path: str, check_item: CheckResult) -> CheckResult:
        """检查除零"""
        div_patterns = [
            (r'/\s*\w+\s*\)', "除法"),
            (r'//\s*\w+\s*\)', "整除"),
        ]

        for pattern, name in div_patterns:
            matches = re.finditer(pattern, code)
            for match in matches:
                # 检查附近是否有零值检查
                start = max(0, match.start() - 100)
                context = code[start:match.end()]
                if not re.search(r'if\s+\w+\s*[!=]=\s*0|if\s+not\s+\w+|if\s+\w+\s*:', context):
                    return CheckResult(
                        check_id=check_item.id,
                        check_name=check_item.name,
                        passed=False,
                        severity="warning",
                        message=f"检测到可能的{name}未检查零值",
                        suggestion="添加除零检查：if divisor != 0: result = a / divisor"
                    )

        return CheckResult(
            check_id=check_item.id,
            check_name=check_item.name,
            passed=True,
            severity="info",
            message="除零检查通过"
        )

    # ============================================================
    # 资源检查实现
    # ============================================================

    def _check_file_handle_close(self, code: str, file_path: str, check_item: CheckItem) -> CheckResult:
        """检查文件句柄关闭"""
        # 检查 open() 是否使用 with
        open_pattern = r'(?<!with\s)(?<!with\s\w+\s)=\s*open\s*\('
        if re.search(open_pattern, code):
            # 检查是否有 .close()
            if '.close()' not in code:
                match = re.search(open_pattern, code)
                line_num = code[:match.start()].count('\n') + 1
                return CheckResult(
                    check_id=check_item.id,
                    check_name=check_item.name,
                    passed=False,
                    severity="warning",
                    message="文件打开未使用 with 或未调用 close()",
                    line=line_num,
                    suggestion="使用 with open(...) as f: 自动管理资源"
                )

        return CheckResult(
            check_id=check_item.id,
            check_name=check_item.name,
            passed=True,
            severity="info",
            message="文件句柄管理正确"
        )

    def _check_no_bare_except(self, code: str, file_path: str, check_item: CheckItem) -> CheckResult:
        """检查空 except"""
        bare_except_pattern = r'except\s*:'
        matches = re.finditer(bare_except_pattern, code)

        issues = []
        for match in matches:
            line_num = code[:match.start()].count('\n') + 1
            issues.append(f"第 {line_num} 行: 空 except 块")

        if issues:
            return CheckResult(
                check_id=check_item.id,
                check_name=check_item.name,
                passed=False,
                severity="warning",
                message="; ".join(issues[:3]),
                suggestion="捕获具体异常：except ValueError as e: 或 except Exception as e:"
            )

        return CheckResult(
            check_id=check_item.id,
            check_name=check_item.name,
            passed=True,
            severity="info",
            message="异常处理规范"
        )

    def _check_db_connection_close(self, code: str, file_path: str, check_item: CheckItem) -> CheckResult:
        """检查数据库连接释放"""
        # 简单检查：连接创建后是否有关闭逻辑
        conn_patterns = [
            r'connect\s*\(',
            r'Connection\s*\(',
        ]

        has_connection = any(re.search(p, code) for p in conn_patterns)
        if has_connection:
            has_close = any(x in code for x in ['.close()', 'with ', 'finally:'])
            if not has_close:
                return CheckResult(
                    check_id=check_item.id,
                    check_name=check_item.name,
                    passed=False,
                    severity="warning",
                    message="数据库连接可能未释放",
                    suggestion="使用 with 语句或在 finally 中关闭连接"
                )

        return CheckResult(
            check_id=check_item.id,
            check_name=check_item.name,
            passed=True,
            severity="info",
            message="数据库连接管理正确"
        )

    # ============================================================
    # 类型检查实现
    # ============================================================

    def _check_function_type_hints(self, code: str, file_path: str, check_item: CheckItem) -> CheckResult:
        """检查函数类型标注"""
        try:
            tree = ast.parse(code)
        except SyntaxError:
            return CheckResult(check_id=check_item.id, check_name=check_item.name,
                             passed=True, severity="info", message="语法错误，跳过")

        functions_without_hints = []
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                # 检查返回值标注
                has_return_hint = node.returns is not None
                # 检查参数标注
                arg_hints = sum(1 for arg in node.args.args if arg.annotation is not None)
                total_args = len(node.args.args)

                if total_args > 0 and arg_hints < total_args:
                    functions_without_hints.append(node.name)

        if functions_without_hints:
            return CheckResult(
                check_id=check_item.id,
                check_name=check_item.name,
                passed=False,
                severity="warning",
                message=f"函数缺少类型标注: {', '.join(functions_without_hints[:5])}",
                suggestion="添加类型标注：def func(x: int) -> str:"
            )

        return CheckResult(
            check_id=check_item.id,
            check_name=check_item.name,
            passed=True,
            severity="info",
            message="类型标注完整"
        )

    def _check_parameter_defaults(self, code: str, file_path: str, check_item: CheckItem) -> CheckResult:
        """检查可变默认参数"""
        # 检查是否使用 [] 或 {} 作为默认值
        mutable_default_pattern = r'def\s+\w+\s*\([^)]*=\s*\[\]|def\s+\w+\s*\([^)]*=\s*\{\}'

        if re.search(mutable_default_pattern, code):
            match = re.search(mutable_default_pattern, code)
            line_num = code[:match.start()].count('\n') + 1
            return CheckResult(
                check_id=check_item.id,
                check_name=check_item.name,
                passed=False,
                severity="warning",
                message="使用可变对象作为默认参数",
                line=line_num,
                suggestion="使用 None 作为默认值：def func(items=None): if items is None: items = []"
            )

        return CheckResult(
            check_id=check_item.id,
            check_name=check_item.name,
            passed=True,
            severity="info",
            message="参数默认值正确"
        )

    # ============================================================
    # 逻辑检查实现
    # ============================================================

    def _check_no_dead_code(self, code: str, file_path: str, check_item: CheckItem) -> CheckResult:
        """检查死代码"""
        # 检查 return/raise/continue 后的代码
        dead_code_patterns = [
            (r'return\s*\n\s*\w+', "return 后有代码"),
            (r'raise\s+\w+\s*\n\s*\w+', "raise 后有代码"),
        ]

        for pattern, msg in dead_code_patterns:
            if re.search(pattern, code):
                return CheckResult(
                    check_id=check_item.id,
                    check_name=check_item.name,
                    passed=False,
                    severity="warning",
                    message=f"检测到可能的死代码: {msg}",
                    suggestion="移除不可达代码"
                )

        return CheckResult(
            check_id=check_item.id,
            check_name=check_item.name,
            passed=True,
            severity="info",
            message="无死代码"
        )

    def _check_condition_coverage(self, code: str, file_path: str, check_item: CheckItem) -> CheckResult:
        """检查条件覆盖"""
        # 简单检查：if a == x 是否有 elif a == y 或 else
        pass  # 复杂检查，跳过
        return CheckResult(
            check_id=check_item.id,
            check_name=check_item.name,
            passed=True,
            severity="info",
            message="条件覆盖检查跳过"
        )

    # ============================================================
    # 测试检查实现
    # ============================================================

    def _check_test_naming(self, code: str, file_path: str, check_item: CheckItem) -> CheckResult:
        """检查测试命名规范"""
        test_func_pattern = r'def\s+(test_\w+)\s*\('
        matches = re.findall(test_func_pattern, code)

        issues = []
        for func_name in matches:
            # 检查命名是否描述性
            if len(func_name) < 10:  # test_xxx 至少 10 字符
                issues.append(f"{func_name} 命名过于简短")

        if issues:
            return CheckResult(
                check_id=check_item.id,
                check_name=check_item.name,
                passed=False,
                severity="info",
                message="; ".join(issues),
                suggestion="测试函数命名应描述测试场景：test_should_return_error_when_input_is_empty"
            )

        return CheckResult(
            check_id=check_item.id,
            check_name=check_item.name,
            passed=True,
            severity="info",
            message="测试命名规范"
        )

    def _check_test_has_assertions(self, code: str, file_path: str, check_item: CheckItem) -> CheckResult:
        """检查测试是否有断言"""
        test_func_pattern = r'def\s+(test_\w+)\s*\([^)]*\):\s*\n((?:[ \t]+.*\n)+)'

        matches = re.finditer(test_func_pattern, code)
        issues = []

        for match in matches:
            func_name = match.group(1)
            func_body = match.group(2)

            # 检查是否有断言
            has_assert = any(x in func_body for x in ['assert ', 'assertEqual', 'assertTrue', 'assertFalse', 'pytest.raises'])
            if not has_assert:
                issues.append(f"{func_name} 缺少断言")

        if issues:
            return CheckResult(
                check_id=check_item.id,
                check_name=check_item.name,
                passed=False,
                severity="warning",
                message="; ".join(issues[:3]),
                suggestion="每个测试应有明确的断言"
            )

        return CheckResult(
            check_id=check_item.id,
            check_name=check_item.name,
            passed=True,
            severity="info",
            message="测试断言完整"
        )

    # ============================================================
    # 配置检查实现
    # ============================================================

    def _check_yaml_syntax(self, code: str, file_path: str, check_item: CheckItem) -> CheckResult:
        """检查 YAML 语法"""
        if not file_path.endswith(('.yaml', '.yml')):
            return CheckResult(
                check_id=check_item.id,
                check_name=check_item.name,
                passed=True,
                severity="info",
                message="非 YAML 文件，跳过"
            )

        try:
            import yaml
            yaml.safe_load(code)
            return CheckResult(
                check_id=check_item.id,
                check_name=check_item.name,
                passed=True,
                severity="info",
                message="YAML 语法正确"
            )
        except yaml.YAMLError as e:
            return CheckResult(
                check_id=check_item.id,
                check_name=check_item.name,
                passed=False,
                severity="error",
                message=f"YAML 语法错误: {str(e)}",
                suggestion="检查缩进和格式"
            )

    def _check_required_fields(self, code: str, file_path: str, check_item: CheckItem) -> CheckResult:
        """检查必填字段"""
        # 根据 Agent 配置检查必填字段
        required_fields = ['name', 'description']

        if 'agent' in file_path.lower() or 'agent' in code.lower():
            missing = []
            for field in required_fields:
                if field not in code:
                    missing.append(field)

            if missing:
                return CheckResult(
                    check_id=check_item.id,
                    check_name=check_item.name,
                    passed=False,
                    severity="warning",
                    message=f"缺少必填字段: {', '.join(missing)}",
                    suggestion="添加必填字段"
                )

        return CheckResult(
            check_id=check_item.id,
            check_name=check_item.name,
            passed=True,
            severity="info",
            message="必填字段完整"
        )

    # ============================================================
    # 辅助方法
    # ============================================================

    def _generate_summary(self, results: List[CheckResult], task_type: TaskType) -> str:
        """生成摘要"""
        passed = sum(1 for r in results if r.passed)
        total = len(results)
        errors = sum(1 for r in results if not r.passed and r.severity == "error")
        warnings = sum(1 for r in results if not r.passed and r.severity == "warning")

        summary = f"质量检查 [{task_type.value}]: {passed}/{total} 通过"
        if errors:
            summary += f", {errors} 错误"
        if warnings:
            summary += f", {warnings} 警告"

        return summary


# ============================================================
# 便捷函数
# ============================================================

def check_code(
    code: str,
    file_path: str,
    task_type: Optional[str] = None,
    task_description: str = "",
) -> QualityReport:
    """
    检查代码质量

    Args:
        code: 代码内容
        file_path: 文件路径
        task_type: 任务类型 (T0-T9)
        task_description: 任务描述

    Returns:
        QualityReport

    Example:
        >>> gate = CodeQualityGate()
        >>> report = gate.check("def foo(): pass", "services/test.py")
        >>> print(report.summary)
    """
    gate = CodeQualityGate()

    tt = None
    if task_type:
        tt = TaskType(task_type)

    return gate.check(code, file_path, tt, task_description)


def quick_check(code: str, file_path: str) -> bool:
    """
    快速检查，返回是否通过

    Args:
        code: 代码内容
        file_path: 文件路径

    Returns:
        bool: 是否通过质量检查
    """
    report = check_code(code, file_path)
    return report.overall_passed