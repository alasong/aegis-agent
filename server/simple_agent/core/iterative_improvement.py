"""
Iterative Improvement Loop - 迭代改进循环

核心原则：反思必须有对应的改进动作，否则是空转

与传统 Self-Reflection 的区别：
- 传统：评估 → 报告问题 → 尝试一次重试 → 结束
- 迭代改进：评估 → 生成改进动作 → 执行改进 → 重新评估 → 循环直到达标
"""

from typing import Dict, Any, Optional, List, Tuple
from dataclasses import dataclass, field
import time
import json

from .result_quality_evaluator import ResultQualityEvaluator, QualityScore


@dataclass
class ImprovementAction:
    """改进动作"""
    action_type: str  # retry, switch_tool, refine_query, abort
    action_params: Dict[str, Any] = field(default_factory=dict)
    root_cause: str = ""
    expected_improvement: str = ""

    def is_valid(self) -> bool:
        """动作是否有效（避免无效重试）"""
        return self.action_type != "abort"

    def is_different_from(self, history: List[Dict]) -> bool:
        """是否与历史动作不同（避免重复尝试）"""
        for h in history:
            past_action = h.get("action")
            if past_action and past_action.action_type == self.action_type:
                if past_action.action_params == self.action_params:
                    return False
        return True


class Improver:
    """
    迭代改进器

    核心职责：
    1. 分析当前状态的问题
    2. 生成具体的改进动作（而非固定规则）
    3. 记录改进历史，避免重复尝试
    """

    def __init__(self, llm_client=None):
        self.llm_client = llm_client
        self.improvement_history: List[Dict] = []

    def suggest_adjustment(
        self,
        tool_name: str,
        original_args: Dict[str, Any],
        quality: QualityScore,
        original_query: str,
        history: Optional[List[Dict]] = None
    ) -> Optional[ImprovementAction]:
        """
        分析问题并生成改进动作

        优先使用LLM智能生成，fallback到规则策略
        """
        if quality.score >= 0.8:
            return None  # 已达标

        history = history or []

        # 基于质量评分的问题分析
        issues = quality.issues()

        # 生成改进动作（规则策略，可被LLM覆盖）
        action = self._generate_action_by_rules(
            tool_name, original_args, quality, original_query, history
        )

        if action and action.is_different_from(history):
            return action

        return None

    def _generate_action_by_rules(
        self,
        tool_name: str,
        original_args: Dict[str, Any],
        quality: QualityScore,
        original_query: str,
        history: List[Dict]
    ) -> Optional[ImprovementAction]:
        """基于规则生成改进动作（No Code策略）"""

        # 1. 相关性低：简化查询
        if quality.relevance < 0.5:
            simplified = self._simplify_query(original_query)
            if simplified != original_args.get("query"):
                return ImprovementAction(
                    action_type="retry",
                    action_params={"query": simplified, **{k: v for k, v in original_args.items() if k != "query"}},
                    root_cause="查询词与结果相关性低",
                    expected_improvement="简化查询词，提高匹配度"
                )

        # 2. 完整性低：增加结果数
        if quality.completeness < 0.5:
            new_max = min(10, original_args.get("max_results", 5) + 3)
            if new_max > original_args.get("max_results", 5):
                return ImprovementAction(
                    action_type="retry",
                    action_params={**original_args, "max_results": new_max, "fetch_content": True},
                    root_cause="结果不完整",
                    expected_improvement="增加结果数量，获取更多信息"
                )

        # 3. 可信度低：切换搜索模式
        if quality.credibility < 0.5:
            return ImprovementAction(
                action_type="retry",
                action_params={**original_args, "mode": "raw"},
                root_cause="来源可信度低",
                expected_improvement="使用原始搜索模式，获取可溯源结果"
            )

        # 4. 时效性低：添加时间限定
        if quality.timeliness < 0.5:
            from datetime import datetime
            current_year = datetime.now().year
            query = original_args.get("query", original_query)
            if str(current_year) not in query:
                return ImprovementAction(
                    action_type="retry",
                    action_params={**original_args, "query": f"{current_year}年 {query}"},
                    root_cause="数据时效性不足",
                    expected_improvement="添加年份限定，获取最新数据"
                )

        # 5. 多次尝试后仍未达标：建议中止或切换工具
        if len(history) >= 2:
            return ImprovementAction(
                action_type="abort",
                action_params={},
                root_cause=f"已尝试{len(history)}次改进仍未达标",
                expected_improvement="建议用户调整问题或稍后重试"
            )

        return None

    def _simplify_query(self, query: str) -> str:
        """简化查询词（通用语法处理）"""
        import re

        # 移除祈使句前缀
        simplified = re.sub(r'^(帮我|请|帮我查|帮我搜索|帮我找一下)', '', query)
        simplified = re.sub(r'^搜索|^查一下|^找一下', '', simplified)

        # 移除多余空格
        simplified = re.sub(r'\s+', ' ', simplified).strip()

        return simplified if len(simplified) >= 2 else query

    def record_improvement(
        self,
        action: ImprovementAction,
        result_quality: float,
        improvement_delta: float
    ):
        """记录改进历史"""
        self.improvement_history.append({
            "action": action,
            "result_quality": result_quality,
            "improvement_delta": improvement_delta,
            "timestamp": time.time()
        })

    async def suggest_with_llm(
        self,
        task: str,
        current_result: Any,
        quality: QualityScore,
        available_tools: List[str],
        history: List[Dict]
    ) -> Optional[ImprovementAction]:
        """
        使用LLM智能生成改进动作（可选）

        当 llm_client 可用时，使用LLM分析问题根因并生成改进建议
        """
        if not self.llm_client:
            return None

        prompt = f"""任务：{task}

当前结果质量：
- 相关性：{quality.relevance:.2f}
- 完整性：{quality.completeness:.2f}
- 可信度：{quality.credibility:.2f}
- 时效性：{quality.timeliness:.2f}

问题：{quality.issues()}

已尝试的改进：{len(history)}次

可用工具：{available_tools}

请生成一个具体的改进动作。输出JSON：
{{
    "root_cause": "问题根因（一句话）",
    "action_type": "retry|abort",
    "action_params": {{}},
    "expected_improvement": "预期效果"
}}
"""
        try:
            response = await self.llm_client.chat([{"role": "user", "content": prompt}])
            content = response.get("content", "{}")

            # 解析JSON
            start = content.find("{")
            end = content.rfind("}") + 1
            if start >= 0 and end > start:
                data = json.loads(content[start:end])
                return ImprovementAction(
                    action_type=data.get("action_type", "abort"),
                    action_params=data.get("action_params", {}),
                    root_cause=data.get("root_cause", ""),
                    expected_improvement=data.get("expected_improvement", "")
                )
        except Exception:
            pass

        return None


class IterativeImprovementLoop:
    """
    迭代改进循环

    流程：
    1. 评估当前状态
    2. 如果达标，返回结果
    3. 如果未达标，生成改进动作
    4. 执行改进
    5. 重新评估
    6. 循环直到达标或无法改进
    """

    def __init__(
        self,
        evaluator: ResultQualityEvaluator,
        improver: Improver,
        quality_threshold: float = 0.7,
        max_iterations: int = 3
    ):
        self.evaluator = evaluator
        self.improver = improver
        self.quality_threshold = quality_threshold
        self.max_iterations = max_iterations

    async def execute(
        self,
        agent,
        task: str,
        initial_result: Any,
        tool_name: str,
        original_args: Dict[str, Any],
        verbose: bool = False
    ) -> Tuple[Any, QualityScore, List[Dict]]:
        """
        执行迭代改进循环

        Args:
            agent: Agent实例
            task: 原始任务
            initial_result: 初始工具结果
            tool_name: 工具名称
            original_args: 原始参数
            verbose: 是否打印详情

        Returns:
            (最终结果, 最终质量评分, 改进历史)
        """
        history = []
        current_result = initial_result
        current_args = original_args.copy()

        for iteration in range(self.max_iterations):
            # Step 1: 评估
            quality = self.evaluator.evaluate(
                tool_name, current_result, task
            )

            if verbose:
                print(f"[改进循环] 迭代 {iteration+1}: 质量分数 {quality.score:.2f}")
                if quality.issues():
                    print(f"  问题: {', '.join(quality.issues())}")

            # Step 2: 检查终止条件
            if quality.score >= self.quality_threshold:
                if verbose:
                    print(f"[改进循环] ✓ 达标！最终分数: {quality.score:.2f}")
                return current_result, quality, history

            # Step 3: 生成改进动作
            action = self.improver.suggest_adjustment(
                tool_name=tool_name,
                original_args=current_args,
                quality=quality,
                original_query=task,
                history=history
            )

            # Step 4: 检查是否可改进
            if action is None or not action.is_valid():
                if verbose:
                    print(f"[改进循环] ✗ 无法进一步改进")
                return current_result, quality, history

            if not action.is_different_from(history):
                if verbose:
                    print(f"[改进循环] ✗ 避免重复尝试")
                return current_result, quality, history

            # Step 5: 执行改进
            if verbose:
                print(f"[改进循环] → 执行改进: {action.action_type}")
                print(f"  原因: {action.root_cause}")
                print(f"  预期: {action.expected_improvement}")

            # 记录改进前质量
            before_quality = quality.score

            # 执行改进动作
            improved_result = await self._execute_improvement(
                agent, tool_name, action, current_args
            )

            # 更新参数（用于下一次迭代）
            if action.action_params:
                current_args = action.action_params

            # Step 6: 记录历史
            history.append({
                "iteration": iteration + 1,
                "action": action,
                "before_quality": before_quality,
                "after_result": improved_result
            })

            self.improver.record_improvement(
                action=action,
                result_quality=before_quality,
                improvement_delta=0  # 将在下一轮评估后计算
            )

            # Step 7: 更新当前结果
            current_result = improved_result

        # 达到最大迭代次数
        final_quality = self.evaluator.evaluate(tool_name, current_result, task)
        if verbose:
            print(f"[改进循环] 达到最大迭代次数 {self.max_iterations}")
            print(f"  最终分数: {final_quality.score:.2f}")

        return current_result, final_quality, history

    async def _execute_improvement(
        self,
        agent,
        tool_name: str,
        action: ImprovementAction,
        current_args: Dict[str, Any]
    ) -> Any:
        """执行改进动作"""
        if action.action_type == "retry":
            # 使用新参数重新执行工具
            tool = agent.tool_registry.get_tool(tool_name)
            if tool:
                return tool.execute(**action.action_params)
            return None

        elif action.action_type == "switch_tool":
            # 切换工具
            new_tool_name = action.action_params.get("new_tool", tool_name)
            new_params = action.action_params.get("params", {})
            tool = agent.tool_registry.get_tool(new_tool_name)
            if tool:
                return tool.execute(**new_params)
            return None

        else:
            # abort 或其他：保持当前结果
            return None


# 单例实例
improver = Improver()


def create_improvement_loop(
    quality_threshold: float = 0.7,
    llm_client=None,
    max_iterations: int = 3
) -> IterativeImprovementLoop:
    """创建迭代改进循环实例"""
    evaluator = ResultQualityEvaluator()
    improver = Improver(llm_client=llm_client)
    return IterativeImprovementLoop(
        evaluator=evaluator,
        improver=improver,
        quality_threshold=quality_threshold,
        max_iterations=max_iterations
    )