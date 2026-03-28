#!/usr/bin/env python3

import unittest
from unittest.mock import Mock
from simple_agent.core import LayeredAgent, create_layered_agent

class TestIntegrationLayeredAgent(unittest.TestCase):
    
    def test_create_layered_agent(self):
        """Test creating layered agent with factory function"""
        agent = create_layered_agent(name="TestAgent")
        self.assertEqual(agent.name, "TestAgent")
        self.assertEqual(agent.__class__.__name__, "LayeredAgent")
    
    def test_layered_agent_run_simple(self):
        """Test layered agent runs simple tasks correctly"""
        mock_llm = Mock()
        mock_llm.chat.return_value = {
            "content": "Simple response",
            "tool_calls": None,
            "finish_reason": "stop"
        }
        
        agent = LayeredAgent(llm=mock_llm)
        result = agent.run("现在几点了？", verbose=False)
        
        self.assertEqual(result, "Simple response")
        mock_llm.chat.assert_called_once()

if __name__ == '__main__':
    unittest.main()