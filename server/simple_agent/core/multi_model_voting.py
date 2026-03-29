"""
MultiModelVoting - 多模型投票机制

支持多模型并行调用，投票选择最佳答案
"""

from typing import List, Dict, Any, Optional, Callable
from dataclasses import dataclass
import asyncio
from concurrent.futures import ThreadPoolExecutor


@dataclass
class ModelResponse:
    """模型响应"""
    model: str
    content: str
    confidence: float
    latency: float
    error: Optional[str] = None


@dataclass
class VotingResult:
    """投票结果"""
    winner: ModelResponse
    all_responses: List[ModelResponse]
    vote_scores: Dict[str, float]
    consensus: bool  # 是否达成共识


class MultiModelVoting:
    """多模型投票"""

    def __init__(
        self,
        models: List[str] = None,
        voting_strategy: str = "confidence",
        min_consensus: float = 0.6
    ):
        """
        Args:
            models: 模型列表 ["glm-5", "qwen3.5-plus", "kimi-k2.5"]
            voting_strategy: 投票策略 (confidence/similarity/length)
            min_consensus: 最低共识阈值
        """
        self.models = models or ["glm-5"]
        self.voting_strategy = voting_strategy
        self.min_consensus = min_consensus

    async def query_all(
        self,
        prompt: str,
        call_fn: Callable,  # 异步调用函数 (model, prompt) -> response
        timeout: float = 30.0
    ) -> List[ModelResponse]:
        """
        并行查询所有模型

        Args:
            prompt: 提示词
            call_fn: 模型调用函数
            timeout: 超时时间

        Returns:
            List[ModelResponse]: 所有模型响应
        """
        tasks = []
        for model in self.models:
            task = self._call_model(model, prompt, call_fn, timeout)
            tasks.append(task)

        responses = await asyncio.gather(*tasks, return_exceptions=True)

        results = []
        for i, resp in enumerate(responses):
            model = self.models[i]
            if isinstance(resp, Exception):
                results.append(ModelResponse(
                    model=model,
                    content="",
                    confidence=0.0,
                    latency=0.0,
                    error=str(resp)
                ))
            else:
                results.append(resp)

        return results

    async def _call_model(
        self,
        model: str,
        prompt: str,
        call_fn: Callable,
        timeout: float
    ) -> ModelResponse:
        """调用单个模型"""
        import time
        start = time.time()

        try:
            response = await asyncio.wait_for(
                call_fn(model, prompt),
                timeout=timeout
            )
            latency = time.time() - start

            return ModelResponse(
                model=model,
                content=response.get("content", ""),
                confidence=response.get("confidence", 0.5),
                latency=latency
            )
        except asyncio.TimeoutError:
            return ModelResponse(
                model=model,
                content="",
                confidence=0.0,
                latency=timeout,
                error="Timeout"
            )
        except Exception as e:
            return ModelResponse(
                model=model,
                content="",
                confidence=0.0,
                latency=0.0,
                error=str(e)
            )

    def vote(self, responses: List[ModelResponse]) -> VotingResult:
        """
        投票选择最佳答案

        Args:
            responses: 所有模型响应

        Returns:
            VotingResult: 投票结果
        """
        # 过滤有效响应
        valid_responses = [r for r in responses if not r.error and r.content]

        if not valid_responses:
            # 所有模型都失败，返回第一个
            return VotingResult(
                winner=responses[0],
                all_responses=responses,
                vote_scores={},
                consensus=False
            )

        # 根据策略计算分数
        vote_scores = {}

        if self.voting_strategy == "confidence":
            # 按置信度投票
            for resp in valid_responses:
                vote_scores[resp.model] = resp.confidence

        elif self.voting_strategy == "similarity":
            # 按相似度投票（答案越一致，分数越高）
            for resp in valid_responses:
                score = self._calculate_similarity_score(resp, valid_responses)
                vote_scores[resp.model] = score

        elif self.voting_strategy == "length":
            # 按答案长度投票（越长越详细）
            for resp in valid_responses:
                vote_scores[resp.model] = min(len(resp.content) / 1000, 1.0)

        else:
            # 默认置信度
            for resp in valid_responses:
                vote_scores[resp.model] = resp.confidence

        # 选择最高分
        winner_model = max(vote_scores.keys(), key=lambda m: vote_scores[m])
        winner = next(r for r in valid_responses if r.model == winner_model)

        # 检查共识
        top_score = vote_scores[winner_model]
        consensus = top_score >= self.min_consensus

        return VotingResult(
            winner=winner,
            all_responses=responses,
            vote_scores=vote_scores,
            consensus=consensus
        )

    def _calculate_similarity_score(
        self,
        target: ModelResponse,
        all_responses: List[ModelResponse]
    ) -> float:
        """计算相似度分数"""
        # 简单实现：检查关键词重叠
        target_words = set(target.content.lower().split())
        scores = []

        for resp in all_responses:
            if resp.model == target.model:
                continue

            resp_words = set(resp.content.lower().split())
            overlap = len(target_words & resp_words)
            union = len(target_words | resp_words)

            if union > 0:
                scores.append(overlap / union)

        return sum(scores) / len(scores) if scores else 0.5

    async def query_and_vote(
        self,
        prompt: str,
        call_fn: Callable,
        timeout: float = 30.0
    ) -> VotingResult:
        """
        一步完成：查询所有模型 + 投票

        Args:
            prompt: 提示词
            call_fn: 模型调用函数
            timeout: 超时时间

        Returns:
            VotingResult: 投票结果
        """
        responses = await self.query_all(prompt, call_fn, timeout)
        return self.vote(responses)


# 便捷函数
async def multi_model_query(
    prompt: str,
    models: List[str] = None,
    call_fn: Callable = None
) -> str:
    """
    多模型查询，返回最佳答案

    Args:
        prompt: 提示词
        models: 模型列表
        call_fn: 模型调用函数

    Returns:
        str: 最佳答案
    """
    voting = MultiModelVoting(models=models)
    result = await voting.query_and_vote(prompt, call_fn)
    return result.winner.content