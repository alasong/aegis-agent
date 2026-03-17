#!/usr/bin/env python3

import unittest
from unittest.mock import Mock, patch
from simple_agent.core.layered_agent import LayeredAgent
from simple_agent.core.task_complexity_estimator import ComplexityLevel
from simple_agent.core.processing_path_selector import ProcessingPath

class TestLayeredAgent(unittest.TestCase):
    
    def setUp(self):
        self.mock_llm = Mock()
        self.mock_llm.chat.return_value = {
            "content": "test response",
            "tool_calls": None,
            "finish_reason": "stop"
        }
        self.agent = LayeredAgent(llm=self.mock_llm)
    
    def test_simple_task_classification(self):
        """Test that simple tasks are classified correctly"""
        simple_tasks = [
            "现在几点了？",
            "计算2+2",
            "今天天气怎么样？"
        ]
        
        for task in simple_tasks:
            with self.subTest(task=task):
                complexity = self.agent.complexity_estimator.estimate(task)
                self.assertEqual(complexity, ComplexityLevel.SIMPLE)
    
    def test_complex_task_classification(self):
        """Test that complex tasks are classified correctly"""
        complex_tasks = [
            "设计微服务架构",
            "实现分布式缓存系统", 
            "构建实时分析仪表板"
        ]
        
        for task in complex_tasks:
            with self.subTest(task=task):
                complexity = self.agent.complexity_estimator.estimate(task)
                self.assertIn(complexity, [ComplexityLevel.MODERATE, ComplexityLevel.COMPLEX])
    
    def test_path_selection(self):
        """Test that paths are selected correctly based on complexity"""
        selector = self.agent.path_selector
        
        # Test simple path
        simple_path = selector._map_complexity_to_path(ComplexityLevel.SIMPLE)
        self.assertEqual(simple_path, ProcessingPath.SIMPLE)
        
        # Test moderate path
        moderate_path = selector._map_complexity_to_path(ComplexityLevel.MODERATE)
        self.assertEqual(moderate_path, ProcessingPath.MODERATE)
        
        # Test complex path
        complex_path = selector._map_complexity_to_path(ComplexityLevel.COMPLEX)
        self.assertEqual(complex_path, ProcessingPath.COMPLEX)

if __name__ == '__main__':
    unittest.main()