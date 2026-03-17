#!/usr/bin/env python3

import asyncio
import unittest
from unittest.mock import Mock, AsyncMock
from simple_agent.core.cached_strategy_router import CachedStrategyRouter

class TestCachedStrategyRouterFixed(unittest.IsolatedAsyncioTestCase):
    
    def setUp(self):
        self.mock_llm = Mock()
        self.mock_llm.chat = AsyncMock(return_value={
            "content": '{"complexity": 0.8, "required_skills": ["coding", "testing", "architecture"], "needs_multiple_professionals": true, "task_type": "development"}',
            "tool_calls": None,
            "finish_reason": "stop"
        })
        self.router = CachedStrategyRouter(llm=self.mock_llm)
    
    async def test_cache_functionality(self):
        complex_task = "设计一个微服务架构并实现核心功能，包括用户认证、数据存储和API接口"
        
        result1 = await self.router.route(complex_task)
        result2 = await self.router.route(complex_task)
        
        self.assertEqual(result1.strategy, result2.strategy)
        self.assertEqual(self.mock_llm.chat.call_count, 1)
    
    async def test_cache_disabled(self):
        router = CachedStrategyRouter(llm=self.mock_llm, enable_cache=False)
        
        complex_task = "设计一个微服务架构并实现核心功能，包括用户认证、数据存储和API接口"
        
        await router.route(complex_task)
        await router.route(complex_task)
        
        self.assertEqual(self.mock_llm.chat.call_count, 2)

if __name__ == '__main__':
    unittest.main()