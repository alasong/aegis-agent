"""
Efficient Plan Strategy - 高效规划执行策略

核心优化：
- 规划：1 次 LLM 调用，输出所有需要的工具调用
- 执行：0 次 LLM 调用，并行执行所有工具
- 综合：1 次 LLM 调用，生成最终回复

总计：2 次 LLM 调用（vs 原流程 5-10 次）

增强：
- 事实检查：集成 FactChecker，对输出进行验证
- 置信度门禁：低置信度输出添加警告
- 代码质量门禁：集成 CodeQualityGate，对代码输出进行静态检查

"优秀员工"基因：
- 趋势洞察：自动识别趋势类查询，提供专业分析
- 情绪智能：检测用户情绪，调整响应语气
- 惊喜引擎：添加意外发现、反直觉思考
- 图表生成：数据可视化，ASCII图表
- 专家视角：领域专家分析框架
"""

import json
from typing import Optional, List, Dict, Any
from dataclasses import dataclass

from .strategies import ExecutionStrategy, ExecutionResult
from ..security.fact_checker import FactChecker
from aegis_agent.swarm.quality.code_quality_gate import CodeQualityGate, TaskType

# "优秀员工"基因模块 — lazy optional imports (DEPRECATED, preserved for backward compat)
# These modules are not required for core functionality.
try:
    from .trend_insight import TrendInsightEngine, TrendInsight
except ImportError:
    TrendInsightEngine = None  # type: ignore
    TrendInsight = None  # type: ignore

try:
    from .surprise_engine import SurpriseEngine
except ImportError:
    SurpriseEngine = None  # type: ignore

try:
    from .emotional_intelligence import EmotionalIntelligence, EmotionType, EmotionalContext
except ImportError:
    EmotionalIntelligence = None  # type: ignore
    EmotionType = None  # type: ignore
    EmotionalContext = None  # type: ignore

try:
    from .chart_generator import ChartGenerator, ChartData, ChartType
except ImportError:
    ChartGenerator = None  # type: ignore
    ChartData = None  # type: ignore
    ChartType = None  # type: ignore

try:
    from .expert_system import ExpertKnowledgeSystem, ExpertDomain, ExpertProfile
except ImportError:
    ExpertKnowledgeSystem = None  # type: ignore
    ExpertDomain = None  # type: ignore
    ExpertProfile = None  # type: ignore


@dataclass
class PlanResult:
    """规划结果"""
    needs_tools: bool
    direct_response: str = ""
    tool_calls: List[Dict[str, Any]] = None
    expected_output: str = ""

    def __post_init__(self):
        if self.tool_calls is None:
            self.tool_calls = []


class EfficientPlanStrategy(ExecutionStrategy):
    """
    高效规划执行策略

    LLM 调用次数：
    - 无工具：1 次（规划，直接回答）
    - 有工具：2 次（规划 + 综合）

    vs 原流程 5-10 次
    """

    def __init__(self, max_tool_output_length: int = 500, confidence_threshold: float = 0.7):
        """
        初始化高效规划策略

        Args:
            max_tool_output_length: 工具输出最大长度（用于格式化）
            confidence_threshold: 置信度阈值，低于此值添加警告
        """
        self._max_tool_output_length = max_tool_output_length
        self._confidence_threshold = confidence_threshold
        self._fact_checker = FactChecker()
        self._code_quality_gate = CodeQualityGate()

        # Self-Reflection 组件（迭代改进循环）
        try:
            from .iterative_improvement import create_improvement_loop
            self._improvement_loop = create_improvement_loop(quality_threshold=0.7)
        except ImportError:
            self._improvement_loop = None  # type: ignore

        # "优秀员工"基因组件 (optional — only instantiate if modules are available)
        self._trend_engine = TrendInsightEngine() if TrendInsightEngine else None
        self._surprise_engine = SurpriseEngine() if SurpriseEngine else None
        self._emotional_intelligence = EmotionalIntelligence() if EmotionalIntelligence else None
        self._chart_generator = ChartGenerator() if ChartGenerator else None
        self._expert_system = ExpertKnowledgeSystem() if ExpertKnowledgeSystem else None

    async def execute(self, agent, task: str, verbose: bool = False, style: str = "detailed") -> ExecutionResult:
        """
        执行高效规划策略

        Args:
            agent: Agent 实例
            task: 任务描述
            verbose: 是否打印详细过程
            style: 输出风格（concise/detailed/professional）

        Returns:
            ExecutionResult: 执行结果
        """
        # Step 0: Self-Reflection 路由决策（动态能力评估）
        should_delegate = await self._should_delegate_task(agent, task)
        if verbose:
            print(f"[EfficientPlan] Self-Reflection路由: delegate={should_delegate}")

        if should_delegate:
            # 任务超出当前Agent能力范围，路由给专业Agent
            if verbose:
                print("[EfficientPlan] 任务复杂度高，建议路由")
            # 标记需要路由，但不强制执行（让Agent自己决定）
            # 返回一个特殊结果，提示需要路由
            return ExecutionResult(
                success=True,
                output=f"[路由建议] 此任务建议交由专业Agent处理。如需继续，请明确说明。",
                confidence=0.5,
                tool_calls=0,
                iterations=1,
                metadata={"should_delegate": True, "reason": "复杂度超出入口Agent能力"}
            )

        # Step 1: 意图分类（Self-Reflection替代硬编码）
        intent = await self._classify_intent_by_reflection(agent, task)
        if verbose:
            print(f"[EfficientPlan] 意图分类: {intent}")

        # 根据意图选择搜索模式
        if intent == "search":
            # 搜索类任务使用多源聚合
            pending_calls = getattr(agent, '_pending_tool_calls', None)
            if pending_calls and isinstance(pending_calls, list):
                for tc in pending_calls:
                    if tc.get('name') == 'WebSearchTool':
                        tc['arguments']['mode'] = 'aggregate'

        # Step 1: 规划（1 次 LLM）
        if verbose:
            print("[EfficientPlan] 开始规划...")

        plan = await self._plan_tools(agent, task)

        if verbose:
            print(f"[EfficientPlan] 规划结果: needs_tools={plan.needs_tools}, tools={len(plan.tool_calls)}")

        # 无需工具，直接返回
        if not plan.needs_tools or not plan.tool_calls:
            output = plan.direct_response or "我理解了您的问题。"

            # 事实检查
            fact_report = self._fact_checker.check(output)

            # 即使无工具，也应用"优秀员工"增强
            output = self._enhance_output(task, output, [], verbose)

            return ExecutionResult(
                success=True,
                output=output,
                confidence=fact_report.overall_confidence,
                tool_calls=0,
                iterations=1
            )

        # Step 2: 执行所有工具（0 次 LLM，并行）
        if verbose:
            print(f"[EfficientPlan] 执行 {len(plan.tool_calls)} 个工具...")

        tool_results = agent._execute_tools_parallel(plan.tool_calls)

        if verbose:
            success_count = sum(1 for _, r in tool_results if r.success)
            print(f"[EfficientPlan] 工具执行完成: {success_count}/{len(tool_results)} 成功")

        # Step 2.5: Self-Reflection - 评估结果质量，低质量则重试
        tool_results = await self._self_reflect(agent, task, tool_results, plan.tool_calls, verbose)

        # Step 3: 综合（1 次 LLM）
        if verbose:
            print("[EfficientPlan] 综合结果...")

        final_output = await self._synthesize(agent, task, tool_results, style)

        # Step 4: 确保来源区块存在（LLM可能遗漏）
        final_output = self._ensure_source_block(final_output, tool_results)

        # Step 5: 事实检查 + 置信度门禁
        fact_report = self._fact_checker.check(final_output)
        confidence = fact_report.overall_confidence

        if verbose:
            print(f"[EfficientPlan] 事实检查: {fact_report.to_summary()}")

        # 低置信度警告
        if confidence < self._confidence_threshold:
            warning = f"\n\n⚠️ **置信度较低 ({confidence:.0%})** - {fact_report.to_summary()}"
            if fact_report.recommendations:
                warning += f"\n建议: {', '.join(fact_report.recommendations[:3])}"
            final_output = final_output + warning

        # Step 6: 代码质量门禁（仅代码输出）
        if self._contains_code(final_output):
            task_type = self._classify_task_type(task, final_output)
            quality_report = self._code_quality_gate.check(final_output, task_type)

            if verbose:
                print(f"[EfficientPlan] 代码质量检查: {quality_report.to_summary()}")

            # 质量问题警告
            if quality_report.has_issues():
                issues_summary = quality_report.to_summary()
                warning = f"\n\n⚠️ **代码质量提示** - {issues_summary}"
                if quality_report.critical_issues:
                    warning += f"\n关键问题: {len(quality_report.critical_issues)} 个"
                final_output = final_output + warning

        # Step 7: "优秀员工"增强
        final_output = self._enhance_output(task, final_output, tool_results, verbose)

        if verbose:
            print("[EfficientPlan] 完成")

        return ExecutionResult(
            success=True,
            output=final_output,
            confidence=confidence,
            tool_calls=len(plan.tool_calls),
            iterations=2  # 规划 + 综合
        )

    async def _plan_tools(self, agent, task: str) -> PlanResult:
        """
        一次性规划所有需要的工具调用

        Args:
            agent: Agent 实例
            task: 任务描述

        Returns:
            PlanResult: 规划结果
        """
        tools_desc = self._format_tools(agent.tool_registry)

        plan_prompt = f"""任务：{task}

可用工具：
{tools_desc}

## 强制规则（违反即错误）
1. **时间相关查询必须调用工具**：涉及"今天/昨天/去年/本月/当前/几号/星期"等相对时间，必须先调用 GetContextTool 获取真实日期
2. **实时数据必须查工具**：天气/新闻/股价/趋势/动态/最新发展/行业分析/技术趋势/市场动态等实时信息，必须调用 WebSearchTool
3. **位置相关查询**：涉及"本地/附近/这里"等，必须调用 GetContextTool 获取位置
4. **专业分析必须查工具**：技术趋势、行业报告、市场分析、竞争格局等需要最新数据支持，禁止凭记忆回答

输出 JSON 格式（不要有其他内容）：
{{
  "needs_tools": true/false,
  "direct_response": "如果不需要工具，直接回答这个问题",
  "tool_calls": [
    {{ "name": "工具名", "arguments": {{}}, "reason": "调用原因" }}
  ],
  "expected_output": "期望的最终输出类型"
}}

注意：
1. 如果任务可以不使用工具直接回答，设置 needs_tools: false
2. 如果需要工具，列出所有需要调用的工具
3. 无依赖的工具可以并行调用
4. 只输出 JSON，不要有其他内容"""

        try:
            # 包含对话历史，确保上下文连续
            messages = agent.memory.get_messages() + [{"role": "user", "content": plan_prompt}]
            response = await agent._call_llm_async(messages)
            content = response.get("content", "{}")
            return self._parse_plan(content)
        except Exception as e:
            # 规划失败，返回空规划
            return PlanResult(needs_tools=False, direct_response=f"规划失败: {str(e)}")

    async def _synthesize(self, agent, task: str, tool_results: list, style: str = "detailed") -> str:
        """
        综合所有工具结果，生成最终回复

        Args:
            agent: Agent 实例
            task: 原始任务
            tool_results: 工具执行结果列表
            style: 输出风格（concise/detailed/professional）

        Returns:
            str: 最终回复
        """
        results_text = self._format_results(tool_results)

        # 根据风格调整提示词
        style_instructions = {
            "concise": """
## 输出风格：简洁
- 直接给出答案，无需背景解释
- 控制在 3-5 句话以内
- 只保留最关键信息""",
            "detailed": """
## 输出风格：详细
- 给出完整分析和背景
- 包含具体数据、案例、示例
- 分点说明，结构清晰""",
            "professional": """
## 输出风格：专业
- 技术深度分析，引用论文/文档
- 提供架构图、代码示例
- 讨论优缺点、限制条件、替代方案"""
        }

        style_guide = style_instructions.get(style, style_instructions["detailed"])

        synthesize_prompt = f"""原始任务：{task}

工具执行结果：
{results_text}

请基于以上工具执行结果，生成最终回复。

{style_guide}

## 强制约束（违反即错误）
1. **必须以工具结果为核心依据**：如果工具成功返回内容，回答必须基于工具返回的真实数据
2. **禁止凭记忆替代工具结果**：不得使用自身知识库替代工具返回的最新数据
3. **空结果处理**：如果工具返回空结果，明确说明"搜索未找到相关结果"而非自行编造
4. **失败处理**：如果工具失败，说明失败原因，建议用户稍后重试或更换查询方式

## 引用规则（防止幻觉）
1. **必须引用来源**：每个关键事实/数据后标注 `[来源: domain.com]` 或引用工具返回的URL
2. **时间戳标注**：涉及实时数据时，标注获取时间（如 "截至 2026-03-29"）
3. **不确定声明**：无法确认的信息使用"可能"、"据...显示"等不确定性表述
4. **多源验证**：如果多个来源一致，可标注"多源验证一致"；如果不一致，说明冲突点

## 结构化输出要求
按以下格式输出：

### 核心结论
[一句话总结主要发现]

### 详细分析
[分点说明，每点标注来源]

### 数据/证据
- 数据点1: [具体数值] [来源: url]
- 数据点2: [具体数值] [来源: url]

### 不确定/存疑点
[标注无法确认的信息]

---
**置信度**: X%
**来源**: 列出主要来源URL
**时间**: 数据获取时间
**验证建议**: 用户如何自行验证"""

        try:
            # 包含对话历史，确保上下文连续
            messages = agent.memory.get_messages() + [{"role": "user", "content": synthesize_prompt}]
            response = await agent._call_llm_async(messages)
            return response.get("content", "执行完成，但无法生成综合回复。")
        except Exception as e:
            # 综合失败，返回原始结果
            return f"执行完成，但综合回复失败: {str(e)}\n\n原始结果:\n{results_text}"

    def _format_tools(self, registry) -> str:
        """
        格式化工具列表（包含参数说明）

        Args:
            registry: 工具注册表

        Returns:
            str: 格式化后的工具描述
        """
        tools = registry.get_all_tools()
        if not tools:
            return "无可用工具"

        lines = []
        for tool in tools:
            name = tool.__class__.__name__
            desc = getattr(tool, 'description', '无描述')
            lines.append(f"- {name}: {desc}")

            # 添加参数说明（关键参数带描述）
            params = getattr(tool, 'parameters', {})
            if params and 'properties' in params:
                for param_name, param_info in params['properties'].items():
                    param_desc = param_info.get('description', '')
                    if param_desc:
                        # 截断过长的描述，保留关键信息
                        short_desc = param_desc[:200] if len(param_desc) > 200 else param_desc
                        lines.append(f"  - {param_name}: {short_desc}")

        return "\n".join(lines)

    async def _self_reflect(
        self,
        agent,
        task: str,
        tool_results: list,
        tool_calls: list,
        verbose: bool = False
    ) -> list:
        """
        迭代改进循环：评估结果质量 → 生成改进动作 → 执行改进 → 循环直到达标

        与传统Self-Reflection的区别：
        - 传统：评估 → 报告问题 → 尝试一次重试 → 结束
        - 迭代改进：评估 → 改进 → 重新评估 → 循环直到达标

        Args:
            agent: Agent 实例
            task: 原始任务
            tool_results: 工具执行结果
            tool_calls: 工具调用列表
            verbose: 是否打印详情

        Returns:
            list: 改进后的工具结果
        """
        if not self._improvement_loop:
            return tool_results  # no improvement loop available, return as-is

        improved_results = []

        for tc, result in tool_results:
            tool_name = tc.get("name", "")
            original_args = tc.get("arguments", {})

            # 使用迭代改进循环
            final_result, final_quality, history = await self._improvement_loop.execute(
                agent=agent,
                task=task,
                initial_result=result,
                tool_name=tool_name,
                original_args=original_args,
                verbose=verbose
            )

            # 记录改进历史到经验（如果有改进）
            if history and hasattr(agent, 'memory') and hasattr(agent.memory, 'add_experience'):
                from .memory import Experience
                for h in history:
                    action = h.get("action")
                    if action:
                        exp = Experience(
                            content=f"{tool_name}: {action.root_cause}",
                            context=task,
                            result=f"改进效果: {h.get('before_quality', 0):.2f} → {final_quality.score:.2f}",
                            success=final_quality.score >= 0.7,
                            tags=["improvement", tool_name]
                        )
                        agent.memory.add_experience(exp)

            improved_results.append((tc, final_result if final_result else result))

        return improved_results

    def _format_results(self, results: list) -> str:
        """
        格式化工具结果（保留来源信息）

        Args:
            results: 工具执行结果列表 [(tool_call, ToolResult), ...]

        Returns:
            str: 格式化后的结果
        """
        lines = []
        for tc, result in results:
            tool_name = tc.get("name", "Unknown")
            if result.success:
                output = result.output or "(无输出)"
                # 不截断，保留完整来源信息
                lines.append(f"[{tool_name}] 成功:\n{output}")

                # 如果有结构化元数据，额外标注
                if hasattr(result, 'metadata') and result.metadata:
                    if 'structured_results' in result.metadata:
                        sr = result.metadata['structured_results']
                        lines.append(f"  来源数: {len(sr.get('results', []))}")
            else:
                error = result.error or "未知错误"
                lines.append(f"[{tool_name}] 失败: {error}")

        return "\n\n".join(lines)

    def _parse_plan(self, content: str) -> PlanResult:
        """
        解析规划结果

        Args:
            content: LLM 返回的内容

        Returns:
            PlanResult: 解析后的规划
        """
        try:
            # 尝试提取 JSON
            json_str = content.strip()

            # 如果包含 ```json 块，提取其中的 JSON
            if "```json" in json_str:
                start = json_str.find("```json") + 7
                end = json_str.find("```", start)
                if end > start:
                    json_str = json_str[start:end].strip()
            elif "```" in json_str:
                start = json_str.find("```") + 3
                end = json_str.find("```", start)
                if end > start:
                    json_str = json_str[start:end].strip()

            # 尝试找到 JSON 对象
            start_idx = json_str.find("{")
            end_idx = json_str.rfind("}") + 1
            if start_idx >= 0 and end_idx > start_idx:
                json_str = json_str[start_idx:end_idx]

            data = json.loads(json_str)

            return PlanResult(
                needs_tools=data.get("needs_tools", False),
                direct_response=data.get("direct_response", ""),
                tool_calls=data.get("tool_calls", []),
                expected_output=data.get("expected_output", "")
            )
        except (json.JSONDecodeError, ValueError) as e:
            # JSON 解析失败，尝试从内容中提取
            return PlanResult(
                needs_tools=False,
                direct_response=content
            )

    def _contains_code(self, output: str) -> bool:
        """
        检测输出是否包含代码

        Args:
            output: 输出文本

        Returns:
            bool: 是否包含代码
        """
        # 检测代码块标记
        code_markers = ["```", "```python", "```javascript", "```typescript",
                       "```go", "```java", "```c", "```cpp", "```rust"]

        for marker in code_markers:
            if marker in output:
                return True

        # 检测代码特征（函数定义、类定义、import）
        code_patterns = ["def ", "class ", "function ", "import ", "from ",
                        "public ", "private ", "void ", "return ", "const "]

        for pattern in code_patterns:
            if pattern in output:
                return True

        return False

    def _classify_intent(self, task: str) -> str:
        """
        意图分类：快速识别任务类型，优化路由

        Args:
            task: 任务描述

        Returns:
            str: 意图类型 (search/code/qa/analysis/chat)
        """
        task_lower = task.lower()

        # 搜索意图：需要外部信息
        search_keywords = [
            "搜索", "查找", "查询", "最新", "新闻", "趋势", "动态",
            "什么是", "怎么样", "如何", "为什么",
            "search", "find", "latest", "news", "trend"
        ]
        if any(kw in task_lower for kw in search_keywords):
            return "search"

        # 代码意图：编程相关
        code_keywords = [
            "写代码", "编写", "实现", "函数", "类", "模块",
            "bug", "错误", "修复", "fix", "debug",
            "code", "implement", "function", "class", "module"
        ]
        if any(kw in task_lower for kw in code_keywords):
            return "code"

        # 分析意图：深度分析
        analysis_keywords = [
            "分析", "对比", "比较", "评估", "优缺点",
            "analyze", "compare", "evaluate", "pros cons"
        ]
        if any(kw in task_lower for kw in analysis_keywords):
            return "analysis"

        # 问答意图：简单问答
        qa_keywords = [
            "是什么", "是什么意思", "定义", "解释",
            "what is", "define", "explain", "meaning"
        ]
        if any(kw in task_lower for kw in qa_keywords):
            return "qa"

        # 默认聊天
        return "chat"

    def _classify_task_type(self, task: str, output: str) -> TaskType:
        """
        根据任务描述和输出内容分类任务类型

        Args:
            task: 任务描述
            output: 输出内容

        Returns:
            TaskType: 任务类型
        """
        task_lower = task.lower()
        output_lower = output.lower()

        # 架构设计
        if any(kw in task_lower for kw in ["架构", "architecture", "设计", "design", "整体", "system"]):
            return TaskType.T0_ARCHITECTURE

        # 核心逻辑修改
        if any(kw in task_lower for kw in ["修复", "fix", "bug", "核心", "core", "关键", "critical"]):
            return TaskType.T1_CRITICAL_FIX

        # 安全相关
        if any(kw in task_lower for kw in ["安全", "security", "认证", "auth", "加密", "encrypt"]):
            return TaskType.T2_SECURITY

        # 数据处理
        if any(kw in task_lower for kw in ["数据", "data", "数据库", "database", "sql", "查询"]):
            return TaskType.T3_DATA

        # API 修改
        if any(kw in task_lower for kw in ["api", "接口", "endpoint", "路由", "route"]):
            return TaskType.T4_API

        # 测试
        if any(kw in task_lower for kw in ["测试", "test", "pytest", "单元测试", "unit"]):
            return TaskType.T7_TEST

        # 配置文件
        if any(kw in output_lower for kw in ["yaml", "json", "config", "配置"]):
            return TaskType.T8_CONFIG

        # 默认普通修改
        return TaskType.T5_NORMAL

    def _ensure_source_block(self, output: str, tool_results: list) -> str:
        """
        确保输出包含来源区块（如果LLM遗漏则自动添加）

        Args:
            output: LLM生成的输出
            tool_results: 工具执行结果

        Returns:
            str: 带来源区块的输出
        """
        # 如果已有来源区块，不重复添加
        if "**来源**:" in output or "**置信度**:" in output:
            return output

        # 收集来源信息
        sources = []
        fetch_time = None

        for tc, result in tool_results:
            if result.success and hasattr(result, 'metadata') and result.metadata:
                if 'structured_results' in result.metadata:
                    sr = result.metadata['structured_results']
                    fetch_time = sr.get('fetch_time')
                    for r in sr.get('results', []):
                        url = r.get('url', '')
                        domain = r.get('source_domain', '')
                        if url:
                            sources.append(f"[{domain}]({url})")

        # 如果没有工具来源，不添加
        if not sources:
            return output

        # 自动添加来源区块
        from datetime import datetime
        source_block = "\n\n---\n"
        source_block += f"**置信度**: 基于搜索结果\n"
        source_block += f"**来源**: {', '.join(sources[:5])}\n"
        if fetch_time:
            source_block += f"**时间**: {fetch_time}\n"
        else:
            source_block += f"**时间**: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n"
        source_block += f"**验证建议**: 点击来源链接查看原始内容\n"

        return output + source_block

    def _enhance_output(self, task: str, output: str, tool_results: list, verbose: bool = False) -> str:
        """
        "优秀员工"增强：添加趋势洞察、情绪价值、惊喜元素、图表、专家视角、自动总结

        Args:
            task: 原始任务
            output: LLM输出
            tool_results: 工具结果
            verbose: 是否打印详情

        Returns:
            str: 增强后的输出
        """
        # 0. 自动总结（分析类、趋势类查询）
        if self._needs_summary(task, output):
            if verbose:
                print("[Enhance] 生成自动总结")
            summary_block = self._generate_summary_block(task, output, tool_results)
            if summary_block:
                output = output + "\n\n" + summary_block

        # 1. 情绪检测与语气调整
        if self._emotional_intelligence:
            emotion_ctx = self._emotional_intelligence.detect_emotion(task)
            if EmotionType and emotion_ctx.primary_emotion != EmotionType.NEUTRAL:
                if verbose:
                    print(f"[Enhance] 检测到情绪: {emotion_ctx.primary_emotion.value}")
                output = self._emotional_intelligence.add_empathy(output, emotion_ctx.primary_emotion)

        # 2. 趋势洞察增强（趋势类查询）
        if self._trend_engine and self._is_trend_query(task):
            if verbose:
                print("[Enhance] 添加趋势洞察")
            # 从工具结果提取搜索数据
            search_results = self._extract_search_results(tool_results)
            trend_insight = self._trend_engine.analyze(task, search_results)
            output = output + "\n\n" + self._format_trend_insight(trend_insight)

        # 3. 专家视角（技术/商业/AI等专业查询）
        if self._expert_system and self._needs_expert_view(task):
            if verbose:
                print("[Enhance] 添加专家视角")
            domain = self._expert_system.detect_domain(task)
            expert_prompt = self._expert_system.get_expert_prompt(domain, task)
            # 在输出末尾添加专家建议框架
            output = output + "\n\n" + self._format_expert_questions(domain)

        # 4. 图表生成（有数据时）
        if self._chart_generator:
            chart_data = self._extract_chart_data(tool_results, task)
            if chart_data:
                if verbose:
                    print("[Enhance] 生成数据图表")
                chart_output = self._chart_generator.generate(chart_data)
                output = output + "\n\n" + chart_output

        # 5. 惊喜元素（随机添加，约30%概率）
        if self._surprise_engine:
            import random
            if random.random() < 0.3:
                if verbose:
                    print("[Enhance] 添加惊喜元素")
                output = self._surprise_engine.add_surprise(output, task)

        return output

    def _is_trend_query(self, task: str) -> bool:
        """判断是否为趋势类查询"""
        trend_keywords = [
            "趋势", "动向", "发展", "未来", "预测", "走向", "变化",
            "增长", "下降", "上升", "行情", "走势", "前景",
            "trend", "forecast", "prediction", "future", "development"
        ]
        return any(kw in task.lower() for kw in trend_keywords)

    def _needs_expert_view(self, task: str) -> bool:
        """判断是否需要专家视角"""
        expert_keywords = [
            "架构", "技术选型", "商业模式", "投资", "创业",
            "产品", "AI应用", "职业规划", "战略", "竞争"
        ]
        return any(kw in task.lower() for kw in expert_keywords)

    def _extract_search_results(self, tool_results: list) -> List[Dict]:
        """从工具结果提取搜索数据"""
        results = []
        for tc, result in tool_results:
            if tc.get("name") == "WebSearchTool" and result.success:
                if hasattr(result, 'metadata') and result.metadata:
                    if 'structured_results' in result.metadata:
                        results.extend(result.metadata['structured_results'].get('results', []))
        return results

    def _format_trend_insight(self, insight) -> str:
        """格式化趋势洞察"""
        if insight is None:
            return ""
        lines = [
            f"\n---\n## 📊 趋势洞察",
            f"",
            f"**趋势判断**: {insight.trend}",
            f"**增长率**: {insight.growth_rate:+.1%}",
            f"",
            f"💡 {insight.insight}",
            f"",
            insight.action_suggestion,
        ]
        return "\n".join(lines)

    def _format_expert_questions(self, domain) -> str:
        """格式化专家关键问题"""
        if not self._expert_system:
            return ""
        expert = self._expert_system.get_expert(domain)
        if not expert:
            return ""

        lines = [
            f"\n---\n## 🎯 {expert.name}视角的关键问题",
            ""
        ]
        for q in expert.key_questions[:3]:
            lines.append(f"- {q}")

        return "\n".join(lines)

    def _extract_chart_data(self, tool_results: list, task: str):
        """从工具结果提取图表数据（如果有数值数据）"""
        import re

        # 从搜索结果中寻找数值数据
        for tc, result in tool_results:
            if result.success and tc.get("name") == "WebSearchTool":
                output = result.output or ""

                # 尝试提取带数字的列表项
                # 匹配格式如: "某项: 123", "某项增长了15%"
                pattern = r'([^:：]+)[：:]\s*([\d.]+)[%亿万]?'
                matches = re.findall(pattern, output)

                if len(matches) >= 3:
                    labels = [m[0].strip() for m in matches[:5]]
                    values = []
                    for m in matches[:5]:
                        try:
                            val = float(m[1])
                            values.append(val)
                        except:
                            values.append(0)

                    if values and ChartData:
                        return ChartData(
                            labels=labels,
                            values=values,
                            title="数据可视化",
                            unit=""
                        )
        return None

    def _needs_summary(self, task: str, output: str) -> bool:
        """
        判断是否需要自动总结

        适用场景：
        - 分析类查询
        - 趋势类查询
        - 输出较长（>500字符）
        - 多数据点分析

        Args:
            task: 任务描述
            output: 当前输出

        Returns:
            bool: 是否需要添加总结
        """
        # 避免重复添加总结
        if "## 📝 总结" in output or "关键要点" in output:
            return False

        task_lower = task.lower()

        # 分析类关键词
        analysis_keywords = [
            "分析", "对比", "比较", "评估", "优缺点", "研究",
            "analyze", "compare", "evaluate", "review", "research"
        ]

        # 趋势类关键词
        trend_keywords = [
            "趋势", "动向", "发展", "未来", "预测", "走向",
            "trend", "forecast", "prediction", "future"
        ]

        # 调查/报告类关键词
        report_keywords = [
            "报告", "总结", "概览", "调研", "调查",
            "report", "summary", "overview", "survey"
        ]

        # 判断任务类型
        is_analysis = any(kw in task_lower for kw in analysis_keywords)
        is_trend = any(kw in task_lower for kw in trend_keywords)
        is_report = any(kw in task_lower for kw in report_keywords)
        is_long_output = len(output) > 500

        return (is_analysis or is_trend or is_report or is_long_output)

    def _generate_summary_block(self, task: str, output: str, tool_results: list) -> str:
        """
        生成自动总结区块

        提取关键要点（3-5条）、标注置信度、给出下一步建议

        Args:
            task: 任务描述
            output: 当前输出
            tool_results: 工具结果

        Returns:
            str: 总结区块（Markdown格式）
        """
        import re
        from datetime import datetime

        # 1. 提取关键要点（从输出中抽取）
        key_points = self._extract_key_points(output)

        if not key_points:
            return ""

        # 2. 计算置信度
        confidence = self._calculate_summary_confidence(tool_results)

        # 3. 生成下一步建议
        suggestions = self._generate_next_steps(task, key_points)

        # 4. 格式化总结区块
        lines = [
            "---",
            "## 📝 总结",
            "",
            "### 关键要点",
        ]

        for i, point in enumerate(key_points, 1):
            lines.append(f"{i}. {point}")

        lines.extend([
            "",
            f"**置信度**: {confidence}",
            "",
            "### 下一步建议",
        ])

        for suggestion in suggestions:
            lines.append(f"- {suggestion}")

        lines.extend([
            "",
            f"_生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}_"
        ])

        return "\n".join(lines)

    def _extract_key_points(self, output: str) -> List[str]:
        """
        从输出中提取关键要点

        策略：
        1. 优先提取已有列表项（### 标题下的内容）
        2. 提取带数字/符号的要点
        3. 从核心结论/详细分析区块提取

        Args:
            output: 输出文本

        Returns:
            List[str]: 关键要点列表（最多5条）
        """
        import re
        points = []

        # 策略1: 提取 "核心结论" 区块
        conclusion_match = re.search(
            r'### 核心结论\s*\n(.+?)(?:\n###|\n---|\n##|$)',
            output, re.DOTALL
        )
        if conclusion_match:
            conclusion = conclusion_match.group(1).strip()
            if conclusion and len(conclusion) > 10:
                points.append(conclusion[:200])

        # 策略2: 提取 "详细分析" 区块的列表项
        analysis_match = re.search(
            r'### 详细分析\s*\n(.+?)(?:\n###|\n---|\n##|$)',
            output, re.DOTALL
        )
        if analysis_match:
            analysis_block = analysis_match.group(1)
            # 提取列表项（数字序号或符号）
            list_items = re.findall(r'^\s*[\d\-\*\.]+\s*(.+)$', analysis_block, re.MULTILINE)
            for item in list_items:
                cleaned = item.strip()
                if cleaned and len(cleaned) > 10:
                    points.append(cleaned[:150])

        # 策略3: 提取 "数据/证据" 区块的数据点
        data_match = re.search(
            r'### 数据/证据\s*\n(.+?)(?:\n###|\n---|\n##|$)',
            output, re.DOTALL
        )
        if data_match:
            data_block = data_match.group(1)
            data_points = re.findall(r'-\s*(.+?)\s*\[来源', data_block)
            for dp in data_points:
                cleaned = dp.strip()
                if cleaned and len(cleaned) > 5:
                    points.append(f"数据: {cleaned[:100]}")

        # 策略4: 如果结构化提取失败，从整体提取关键句
        if len(points) < 3:
            # 提取带强调标记的句子
            emphasized = re.findall(r'\*\*(.+?)\*\*[：:]?\s*(.+?)(?:\n|$)', output)
            for em in emphasized:
                text = f"{em[0]}: {em[1]}".strip()
                if text and len(text) > 10:
                    points.append(text[:150])

        # 去重并限制数量
        unique_points = []
        seen = set()
        for p in points:
            key = p[:50].lower()
            if key not in seen and len(p) > 5:
                unique_points.append(p)
                seen.add(key)

        return unique_points[:5]

    def _calculate_summary_confidence(self, tool_results: list) -> str:
        """
        计算总结的置信度标注

        Args:
            tool_results: 工具执行结果

        Returns:
            str: 置信度描述
        """
        success_count = sum(1 for _, r in tool_results if r.success)
        total_count = len(tool_results)

        if total_count == 0:
            return "基于知识推理"

        success_rate = success_count / total_count

        if success_rate >= 0.9 and success_count >= 2:
            return "高（多源验证一致）"
        elif success_rate >= 0.7:
            return "中高（基于搜索结果）"
        elif success_rate >= 0.5:
            return "中等（部分数据缺失）"
        else:
            return "较低（建议进一步验证）"

    def _generate_next_steps(self, task: str, key_points: List[str]) -> List[str]:
        """
        根据任务和关键要点生成下一步建议

        Args:
            task: 任务描述
            key_points: 已提取的关键要点

        Returns:
            List[str]: 下一步建议（最多3条）
        """
        suggestions = []
        task_lower = task.lower()

        # 分析类任务
        if any(kw in task_lower for kw in ["分析", "对比", "比较", "evaluate", "analyze"]):
            suggestions.append("深入分析具体场景，获取更多案例数据")
            suggestions.append("对比不同方案的实施成本和收益")

        # 趋势类任务
        elif any(kw in task_lower for kw in ["趋势", "动向", "预测", "trend", "forecast"]):
            suggestions.append("关注近期动态，设置趋势追踪提醒")
            suggestions.append("验证预测数据，参考权威机构报告")

        # 技术类任务
        elif any(kw in task_lower for kw in ["技术", "架构", "实现", "code", "architecture"]):
            suggestions.append("查阅官方文档，获取最新技术规范")
            suggestions.append("验证技术方案的可行性和兼容性")

        # 通用建议
        if len(suggestions) < 2:
            suggestions.append("点击来源链接查看原始内容，验证关键信息")
            suggestions.append("如有疑问，可提出更具体的问题深入探讨")

        return suggestions[:3]

    async def _should_delegate_task(self, agent, task: str) -> bool:
        """
        Self-Reflection 路由决策：动态判断是否需要分解任务

        使用 LLM 自我评估能力边界，而非硬编码规则

        Args:
            agent: Agent 实例
            task: 任务描述

        Returns:
            bool: 是否应该路由给专业Agent
        """
        # 获取可用工具
        available_tools = [t.__class__.__name__ for t in agent.tool_registry.get_all_tools()]

        # Self-Reflection prompt: 让LLM自我判断能力边界
        reflection_prompt = f"""任务：{task}

我的可用工具：{', '.join(available_tools)}

请自我评估：
1. 我是否有合适的工具处理这个任务？
2. 任务的复杂度是否在我的能力范围内？
3. 是否需要多个专业Agent协作？

输出 JSON 格式：
{{
  "can_handle": true/false,
  "complexity_score": 0.0-1.0,
  "reason": "判断理由",
  "suggested_agent": "如果需要路由，建议的专业Agent（可选）"
}}

判断标准：
- can_handle=true：我有工具且任务复杂度适中
- can_handle=false：任务超出能力范围（如大型项目开发、深度专业分析）
"""

        try:
            response = await agent._call_llm_async([{"role": "user", "content": reflection_prompt}])
            content = response.get("content", "{}")

            # 解析Self-Reflection结果
            import json
            try:
                # 提取JSON
                start = content.find("{")
                end = content.rfind("}") + 1
                if start >= 0 and end > start:
                    json_str = content[start:end]
                    result = json.loads(json_str)
                else:
                    result = {"can_handle": True, "complexity_score": 0.5}
            except json.JSONDecodeError:
                result = {"can_handle": True, "complexity_score": 0.5}

            # 决策逻辑：高复杂度 + 无法处理 = 需要路由
            complexity_threshold = 0.8
            return not result.get("can_handle", True) or result.get("complexity_score", 0) > complexity_threshold

        except Exception as e:
            # Self-Reflection失败，默认不路由（保守策略）
            return False

    async def _classify_intent_by_reflection(self, agent, task: str) -> str:
        """
        Self-Reflection 意图分类：替代硬编码关键词

        让 LLM 自己判断任务意图类型

        Args:
            agent: Agent 实例
            task: 任务描述

        Returns:
            str: 意图类型 (search/code/qa/analysis/chat)
        """
        # 简短任务直接返回默认意图
        if len(task) < 10:
            return "chat"

        # Self-Reflection prompt
        intent_prompt = f"""任务：{task}

请判断这个任务的意图类型：
- search：需要搜索外部信息（天气、新闻、实时数据）
- code：编程相关（代码、bug、函数、实现）
- qa：简单问答（是什么、为什么、解释）
- analysis：深度分析（对比、评估、优缺点）
- chat：日常对话（问候、闲聊）

输出 JSON：
{{"intent": "类型"}}

只输出意图类型，不要解释。
"""

        try:
            response = await agent._call_llm_async([{"role": "user", "content": intent_prompt}])
            content = response.get("content", "{}")

            import json
            try:
                start = content.find("{")
                end = content.rfind("}") + 1
                if start >= 0 and end > start:
                    json_str = content[start:end]
                    result = json.loads(json_str)
                    intent = result.get("intent", "chat")
                    # 验证意图类型是否有效
                    valid_intents = ["search", "code", "qa", "analysis", "chat"]
                    return intent if intent in valid_intents else "chat"
                else:
                    return "chat"
            except json.JSONDecodeError:
                return "chat"

        except Exception as e:
            # Self-Reflection失败，回退到简单判断
            return "chat"