"""
ReflectiveReasoning - 多轮反思推理模块

通过自我批评和改进循环，提高输出质量
"""

from typing import Optional, Tuple
from dataclasses import dataclass


@dataclass
class CritiqueResult:
    """批评结果"""
    issues: list  # 发现的问题
    suggestions: list  # 改进建议
    confidence: float  # 置信度 (0-1)
    should_improve: bool  # 是否需要改进


class ReflectiveReasoning:
    """多轮反思推理"""

    def __init__(self, max_rounds: int = 3, confidence_threshold: float = 0.9):
        """
        Args:
            max_rounds: 最大反思轮数
            confidence_threshold: 置信度阈值，超过则停止反思
        """
        self.max_rounds = max_rounds
        self.confidence_threshold = confidence_threshold

    async def reason_with_reflection(
        self,
        generate_fn,  # 生成函数
        task: str,
        context: str = "",
        verbose: bool = False
    ) -> Tuple[str, int]:
        """
        带反思的推理

        Args:
            generate_fn: 异步生成函数 (prompt) -> response
            task: 任务描述
            context: 上下文信息
            verbose: 是否打印过程

        Returns:
            Tuple[str, int]: (最终答案, 反思轮数)
        """
        current_answer = ""
        rounds = 0

        for round_num in range(self.max_rounds):
            rounds = round_num + 1

            if round_num == 0:
                # 第一轮：生成初步答案
                prompt = self._build_initial_prompt(task, context)
            else:
                # 后续轮：改进答案
                prompt = self._build_improvement_prompt(task, current_answer, critique)

            if verbose:
                print(f"[Reflection] Round {rounds}...")

            # 生成答案
            current_answer = await generate_fn(prompt)

            # 自我批评
            critique = await self._critique(generate_fn, current_answer, task)

            if verbose:
                print(f"[Reflection] Confidence: {critique.confidence:.2f}")
                if critique.issues:
                    print(f"[Reflection] Issues: {critique.issues[:2]}")

            # 如果置信度足够高，停止反思
            if critique.confidence >= self.confidence_threshold:
                if verbose:
                    print(f"[Reflection] Stopped at round {rounds} (confidence OK)")
                break

        return current_answer, rounds

    async def _critique(
        self,
        generate_fn,
        answer: str,
        task: str
    ) -> CritiqueResult:
        """
        自我批评

        Args:
            generate_fn: 生成函数
            answer: 当前答案
            task: 原始任务

        Returns:
            CritiqueResult: 批评结果
        """
        critique_prompt = f"""请对以下回答进行批评性评估：

原始问题：{task}

当前回答：
{answer}

请评估：
1. 回答是否完整解决了问题？
2. 是否有逻辑错误或事实错误？
3. 是否有遗漏的关键信息？
4. 输出格式是否规范？

请以JSON格式输出：
{{
    "confidence": 0.0-1.0,
    "issues": ["问题1", "问题2"],
    "suggestions": ["建议1", "建议2"],
    "should_improve": true/false
}}"""

        try:
            response = await generate_fn(critique_prompt)

            # 解析JSON
            import json
            # 提取JSON部分
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            if json_start >= 0 and json_end > json_start:
                json_str = response[json_start:json_end]
                data = json.loads(json_str)

                return CritiqueResult(
                    issues=data.get('issues', []),
                    suggestions=data.get('suggestions', []),
                    confidence=data.get('confidence', 0.5),
                    should_improve=data.get('should_improve', False)
                )
        except Exception:
            pass

        # 默认返回
        return CritiqueResult(
            issues=[],
            suggestions=[],
            confidence=0.7,
            should_improve=False
        )

    def _build_initial_prompt(self, task: str, context: str) -> str:
        """构建初始提示"""
        if context:
            return f"""上下文信息：
{context}

任务：{task}

请基于上下文信息回答问题，确保：
1. 回答完整准确
2. 引用具体来源
3. 标注不确定的信息"""
        return task

    def _build_improvement_prompt(self, task: str, answer: str, critique: CritiqueResult) -> str:
        """构建改进提示"""
        issues_str = '\n'.join(f"- {i}" for i in critique.issues)
        suggestions_str = '\n'.join(f"- {s}" for s in critique.suggestions)

        return f"""请改进以下回答：

原始问题：{task}

当前回答：
{answer}

发现的问题：
{issues_str}

改进建议：
{suggestions_str}

请输出改进后的回答，确保：
1. 修复所有提到的问题
2. 保持回答的完整性
3. 不引入新的错误"""