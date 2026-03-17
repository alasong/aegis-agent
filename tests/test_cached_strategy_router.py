#!/usr/bin/env python3

import asyncio
import unittest
from unittest.mock import Mock, AsyncMock
from simple_agent.core.cached_strategy_router import CachedStrategyRouter
from simple_agent.core.strategy_router import StrategyResult

class TestCachedStrategyRouter(unittest.IsolatedAsyncioTestCase):
    
    def setUp(self):
        self.mock_llm = Mock()
        self.mock_llm.chat = AsyncMock(return_value={
            "content": "test response",
            "tool_calls": None,
            "finish_reason": "stop"
        })
        self.router = CachedStrategyRouter(llm=self.mock_llm)
    
    async def test_cache_hit(self):
        """Test cache hit scenario"""
        # First call - should miss cache and call LLM
        result1 = await self.router.route("设计微服务架构")
        
        # Second call - should hit cache
        result2 = await self.router.route("设计微服务架构")
        
        # Both results should be the same
        self.assertEqual(result1, result2)
        # LLM should be called only once
        self.assertEqual(self.mock_llm.chat.call_count, 1)
    
    async def test_cache_disabled(self):
        """Test with cache disabled"""
        router = CachedStrategyRouter(llm=self.mock_llm, enable_cache=False)
        
        # Two calls should both call LLM
        await router.route("设计微服务架构")
        await router.route("设计微服务架构")
        
        self.assertEqual(self.mock_llm.chat.call_count, 2)
    
    async def test_different_tasks(self):
        """Test different tasks don't share cache"""
        router = CachedStrategyRouter(llm=self.mock_llm)
        
        await router.route("设计微服务架构")
        await router.route("实现分布式缓存系统")
        
        # Should call LLM twice for different tasks
        self.assertEqual(self.mock_llm.chat.call_count, 2)

if __name__ == '__main__':
    unittest.main()