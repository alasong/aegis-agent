"""
协作模式测试
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch
from dataclasses import dataclass

from simple_agent.swarm.collaboration_patterns import (
    PairProgramming,
    SwarmBrainstorming,
    CodeReviewLoop,
    MarketBasedAllocation,
    CollaborationResult,
    FeedbackQuality,
)


@dataclass
class MockAgent:
    """Mock Agent for testing"""

    name: str
    description: str = ""
    run_return: str = "Mock response"

    def run(self, prompt, verbose=False):
        return self.run_return


class AsyncMockAgent:
    """Async Mock Agent"""

    def __init__(self, name: str, run_return: str = "Mock response"):
        self.name = name
        self.run_return = run_return

    async def run(self, prompt, verbose=False):
        return self.run_return


class TestCollaborationResult:
    """测试 CollaborationResult"""

    def test_result_creation(self):
        """测试创建结果"""
        result = CollaborationResult(
            success=True,
            output="Test output",
            participants=["agent1", "agent2"],
            iterations=3,
            execution_time=1.5,
        )
        assert result.success is True
        assert result.output == "Test output"
        assert len(result.participants) == 2

    def test_to_dict(self):
        """测试序列化"""
        result = CollaborationResult(
            success=True,
            output="A" * 600,  # 长输出
            participants=["agent1"],
            iterations=1,
            execution_time=1.0,
        )
        d = result.to_dict()
        assert d["success"] is True
        assert len(d["output"]) == 500  # 截断


class TestPairProgramming:
    """测试结对编程模式"""

    @pytest.fixture
    def driver(self):
        return AsyncMockAgent("Driver", "def hello(): pass")

    @pytest.fixture
    def navigator(self):
        return AsyncMockAgent("Navigator", "LGTM, code looks good")

    @pytest.mark.asyncio
    async def test_pair_programming_success(self, driver, navigator):
        """测试结对编程成功"""
        pair = PairProgramming(driver, navigator, max_iterations=2)
        result = await pair.execute("实现 hello 函数")

        assert isinstance(result, CollaborationResult)
        assert "Driver" in result.participants
        assert "Navigator" in result.participants

    @pytest.mark.asyncio
    async def test_pair_programming_iterations(self, driver, navigator):
        """测试结对编程迭代"""
        # Navigator 第一次不通过，第二次通过
        navigator.run_return = "需要修改"

        pair = PairProgramming(driver, navigator, max_iterations=3)
        result = await pair.execute("实现函数")

        assert result.iterations >= 1

    @pytest.mark.asyncio
    async def test_is_approved(self, driver, navigator):
        """测试审批检测"""
        pair = PairProgramming(driver, navigator)

        assert pair._is_approved("LGTM, looks good")
        assert pair._is_approved("无需修改，通过")
        assert pair._is_approved("approved")
        assert not pair._is_approved("需要修改")


class TestSwarmBrainstorming:
    """测试群体头脑风暴"""

    @pytest.fixture
    def agents(self):
        return [
            AsyncMockAgent("Agent1", "方案1: xxx"),
            AsyncMockAgent("Agent2", "方案2: yyy"),
            AsyncMockAgent("Agent3", "方案3: zzz"),
        ]

    @pytest.mark.asyncio
    async def test_brainstorm_execution(self, agents):
        """测试头脑风暴执行"""
        brainstorm = SwarmBrainstorming(agents=agents)
        result = await brainstorm.execute("如何设计系统架构？")

        assert isinstance(result, CollaborationResult)
        assert result.success is True
        assert len(result.participants) == 3
        assert result.iterations == 3  # 3 个阶段

    @pytest.mark.asyncio
    async def test_brainstorm_with_evaluator(self, agents):
        """测试带评估者的头脑风暴"""
        evaluator = AsyncMockAgent("Evaluator", "最终推荐方案1")

        brainstorm = SwarmBrainstorming(agents=agents, evaluator=evaluator)
        result = await brainstorm.execute("选择最佳方案")

        assert result.success is True


class TestCodeReviewLoop:
    """测试代码审查循环"""

    @pytest.fixture
    def developer(self):
        return AsyncMockAgent("Developer", "def code(): pass")

    @pytest.fixture
    def reviewers(self):
        return [
            AsyncMockAgent("Reviewer1", "LGTM"),
            AsyncMockAgent("Reviewer2", "通过"),
        ]

    @pytest.mark.asyncio
    async def test_review_loop_success(self, developer, reviewers):
        """测试审查循环成功"""
        review_loop = CodeReviewLoop(
            developer=developer, reviewers=reviewers, max_rounds=2
        )
        result = await review_loop.execute("实现功能")

        assert isinstance(result, CollaborationResult)
        assert "Developer" in result.participants
        assert "Reviewer1" in result.participants

    @pytest.mark.asyncio
    async def test_review_loop_needs_modification(self, developer, reviewers):
        """测试需要修改的审查"""
        # Reviewer1 要求修改
        reviewers[0].run_return = "需要修改命名"

        review_loop = CodeReviewLoop(
            developer=developer, reviewers=reviewers, max_rounds=3
        )
        result = await review_loop.execute("实现功能")

        assert result.iterations >= 1

    @pytest.mark.asyncio
    async def test_is_approved(self, developer, reviewers):
        """测试审批检测"""
        review_loop = CodeReviewLoop(developer, reviewers)

        assert review_loop._is_approved("LGTM")
        assert review_loop._is_approved("通过")
        assert review_loop._is_approved("approved")
        assert not review_loop._is_approved("需要修改")


class TestMarketBasedAllocation:
    """测试基于市场的任务分配"""

    @pytest.fixture
    def agents(self):
        return [
            AsyncMockAgent("Python专家", "0.9"),
            AsyncMockAgent("Java专家", "0.6"),
            AsyncMockAgent("Go专家", "0.7"),
        ]

    @pytest.mark.asyncio
    async def test_market_allocation(self, agents):
        """测试市场分配"""
        market = MarketBasedAllocation(agents=agents)
        winner, bid = await market.allocate("实现 Python Web 服务")

        assert winner is not None
        assert 0.0 <= bid <= 1.0

    @pytest.mark.asyncio
    async def test_market_allocation_all_bids(self, agents):
        """测试所有竞标"""
        market = MarketBasedAllocation(agents=agents)
        winner, bid = await market.allocate("开发后端 API", verbose=True)

        # 应该选择最高出价者
        assert winner.name in ["Python专家", "Java专家", "Go专家"]


class TestFeedbackQuality:
    """测试反馈质量评估"""

    def test_feedback_quality_enum(self):
        """测试反馈质量枚举"""
        assert FeedbackQuality.TOO_SHORT.value == "too_short"
        assert FeedbackQuality.TOO_VAGUE.value == "too_vague"
        assert FeedbackQuality.POOR.value == "poor"
        assert FeedbackQuality.PARTIAL.value == "partial"
        assert FeedbackQuality.GOOD.value == "good"
        assert FeedbackQuality.EXCELLENT.value == "excellent"


class TestPairProgrammingFeedback:
    """测试结对编程反馈质量评估"""

    def test_evaluate_too_short(self):
        """测试过短反馈"""
        driver = AsyncMockAgent("Driver", "code")
        navigator = AsyncMockAgent("Navigator", "ok")
        pair = PairProgramming(driver, navigator, enable_feedback_evaluation=True)

        quality = pair._evaluate_feedback_quality("ok")
        assert quality == FeedbackQuality.TOO_SHORT

    def test_evaluate_good_feedback(self):
        """测试良好反馈"""
        driver = AsyncMockAgent("Driver", "code")
        navigator = AsyncMockAgent("Navigator", "LGTM")
        pair = PairProgramming(driver, navigator, enable_feedback_evaluation=True)

        feedback = """代码审查结果：
        1. 第 10 行的变量命名不清晰，建议改为 user_name
        2. 第 15 行缺少错误处理，建议添加 try-except
        建议修改后再提交。
        """
        quality = pair._evaluate_feedback_quality(feedback)
        assert quality in [FeedbackQuality.GOOD, FeedbackQuality.EXCELLENT]

    def test_should_reject_feedback(self):
        """测试拒绝低质量反馈"""
        driver = AsyncMockAgent("Driver", "code")
        navigator = AsyncMockAgent("Navigator", "LGTM")
        pair = PairProgramming(driver, navigator, enable_feedback_evaluation=True)

        assert pair._should_reject_feedback("ok") is True
        assert pair._should_reject_feedback("不好") is True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
