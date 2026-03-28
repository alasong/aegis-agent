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
"""

import json
from typing import Optional, List, Dict, Any
from dataclasses import dataclass

from .strategies import ExecutionStrategy, ExecutionResult
from ..security.fact_checker import FactChecker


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

    async def execute(self, agent, task: str, verbose: bool = False) -> ExecutionResult:
        """
        执行高效规划策略

        Args:
            agent: Agent 实例
            task: 任务描述
            verbose: 是否打印详细过程

        Returns:
            ExecutionResult: 执行结果
        """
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

        # Step 3: 综合（1 次 LLM）
        if verbose:
            print("[EfficientPlan] 综合结果...")

        final_output = await self._synthesize(agent, task, tool_results)

        # Step 4: 事实检查 + 置信度门禁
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
            response = await agent._call_llm_async([{"role": "user", "content": plan_prompt}])
            content = response.get("content", "{}")
            return self._parse_plan(content)
        except Exception as e:
            # 规划失败，返回空规划
            return PlanResult(needs_tools=False, direct_response=f"规划失败: {str(e)}")

    async def _synthesize(self, agent, task: str, tool_results: list) -> str:
        """
        综合所有工具结果，生成最终回复

        Args:
            agent: Agent 实例
            task: 原始任务
            tool_results: 工具执行结果列表

        Returns:
            str: 最终回复
        """
        results_text = self._format_results(tool_results)

        synthesize_prompt = f"""原始任务：{task}

工具执行结果：
{results_text}

请基于以上工具执行结果，生成简洁、有用的最终回复。

## 强制约束（违反即错误）
1. **必须以工具结果为核心依据**：如果工具成功返回内容，回答必须基于工具返回的真实数据
2. **禁止凭记忆替代工具结果**：不得使用自身知识库替代工具返回的最新数据
3. **空结果处理**：如果工具返回空结果，明确说明"搜索未找到相关结果"而非自行编造
4. **失败处理**：如果工具失败，说明失败原因，建议用户稍后重试或更换查询方式

## 输出质量要求
- 专业问题必须给技术深度分析，提供具体数据、指标、案例
- 引用来源、时间戳、关键结论，禁止空洞概述
- 使用中文回复"""

        try:
            response = await agent._call_llm_async([{"role": "user", "content": synthesize_prompt}])
            return response.get("content", "执行完成，但无法生成综合回复。")
        except Exception as e:
            # 综合失败，返回原始结果
            return f"执行完成，但综合回复失败: {str(e)}\n\n原始结果:\n{results_text}"

    def _format_tools(self, registry) -> str:
        """
        格式化工具列表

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

        return "\n".join(lines)

    def _format_results(self, results: list) -> str:
        """
        格式化工具结果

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
                # 截断过长的输出
                if len(output) > self._max_tool_output_length:
                    output = output[:self._max_tool_output_length] + "..."
                lines.append(f"[{tool_name}] 成功:\n{output}")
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