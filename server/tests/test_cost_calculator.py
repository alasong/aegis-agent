from simple_agent.core.cost_tracking.cost_calculator import CostCalculator, create_default_calculator


def test_create_cost_calculator_with_default_configuration():
    calculator = create_default_calculator()
    
    assert calculator is not None
    assert 'gpt-4' in calculator.pricing_models
    assert 'claude-3-opus' in calculator.pricing_models
    assert 'default' in calculator.pricing_models


def test_calculate_cost_for_openai_model():
    calculator = CostCalculator()
    
    cost = calculator.calculate_cost('gpt-4', 1000, 500)
    
    expected_cost = 0.03 + 0.03
    assert abs(cost - expected_cost) < 0.0001


def test_calculate_cost_for_claude_model():
    calculator = CostCalculator()
    
    cost = calculator.calculate_cost('claude-3-opus', 2000, 1000)
    
    expected_cost = 0.03 + 0.075
    assert abs(cost - expected_cost) < 0.0001


def test_calculate_cost_with_unknown_model():
    calculator = CostCalculator()
    
    cost = calculator.calculate_cost('unknown-model', 1000, 1000)
    
    expected_cost = 0.001 + 0.003
    assert abs(cost - expected_cost) < 0.0001


def test_get_model_cost():
    calculator = CostCalculator()
    
    model_cost = calculator.get_model_cost('gpt-3.5-turbo')
    
    assert model_cost is not None
    assert 'input' in model_cost
    assert 'output' in model_cost
    assert model_cost['input'] == 0.0005
    assert model_cost['output'] == 0.0015


def test_add_custom_model_pricing():
    calculator = CostCalculator()
    
    calculator.add_model_pricing('custom-model', 0.01, 0.02)
    
    model_cost = calculator.get_model_cost('custom-model')
    assert model_cost is not None
    assert model_cost['input'] == 0.01
    assert model_cost['output'] == 0.02
    
    cost = calculator.calculate_cost('custom-model', 1000, 1000)
    expected_cost = 0.01 + 0.02
    assert abs(cost - expected_cost) < 0.0001


def test_custom_pricing_override():
    custom_pricing = {
        'gpt-4': {'input': 0.1, 'output': 0.2}
    }
    calculator = CostCalculator(custom_pricing=custom_pricing)
    
    cost = calculator.calculate_cost('gpt-4', 1000, 1000)
    
    expected_cost = 0.1 + 0.2
    assert abs(cost - expected_cost) < 0.0001
    
    claude_cost = calculator.calculate_cost('claude-3-opus', 1000, 1000)
    expected_claude_cost = 0.015 + 0.075
    assert abs(claude_cost - expected_claude_cost) < 0.0001