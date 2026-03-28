#!/usr/bin/env python3

import unittest
from simple_agent.core.cost_tracking.budget_controller import BudgetController
from simple_agent.core.cost_tracking.cost_calculator import CostCalculator

class TestBudgetControl(unittest.TestCase):
    
    def test_budget_controller_basic(self):
        """Test basic budget controller functionality"""
        controller = BudgetController(initial_budget=10.0)
        
        # Add some costs
        success1 = controller.add_cost(2.0, "LLM call 1")
        success2 = controller.add_cost(3.0, "LLM call 2")
        success3 = controller.add_cost(6.0, "LLM call 3")  # This should fail
        
        self.assertTrue(success1)
        self.assertTrue(success2)
        self.assertFalse(success3)
        
        # Check budget status
        remaining = controller.get_remaining_budget()
        utilization = controller.get_budget_utilization()
        
        self.assertEqual(remaining, 5.0)  # 10 - 2 - 3 = 5
        self.assertEqual(utilization, 0.5)  # 5/10 = 0.5
    
    def test_cost_calculator(self):
        """Test cost calculator functionality"""
        calculator = CostCalculator()
        
        # Test OpenAI pricing
        cost1 = calculator.calculate_cost("gpt-4", 1000, 500)
        expected1 = (1000/1000) * 0.03 + (500/1000) * 0.06
        self.assertAlmostEqual(cost1, expected1, places=6)
        
        # Test GPT-3.5 pricing
        cost2 = calculator.calculate_cost("gpt-3.5-turbo", 2000, 1000)
        expected2 = (2000/1000) * 0.0005 + (1000/1000) * 0.0015
        self.assertAlmostEqual(cost2, expected2, places=6)
        
        # Test unknown model (should use default)
        cost3 = calculator.calculate_cost("unknown-model", 1000, 1000)
        expected3 = (1000/1000) * 0.001 + (1000/1000) * 0.003
        self.assertAlmostEqual(cost3, expected3, places=6)

if __name__ == '__main__':
    unittest.main()