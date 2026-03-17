from typing import Dict, Optional


class CostCalculator:
    PRICING_MODELS = {
        'gpt-4': {'input': 0.03, 'output': 0.06},
        'gpt-4-32k': {'input': 0.06, 'output': 0.12},
        'gpt-3.5-turbo': {'input': 0.0005, 'output': 0.0015},
        'gpt-3.5-turbo-16k': {'input': 0.003, 'output': 0.004},
        
        'claude-3-opus': {'input': 0.015, 'output': 0.075},
        'claude-3-sonnet': {'input': 0.003, 'output': 0.015},
        'claude-3-haiku': {'input': 0.00025, 'output': 0.00125},
        'claude-2': {'input': 0.008, 'output': 0.024},
        'claude-instant': {'input': 0.0008, 'output': 0.0024},
        
        'gemini-pro': {'input': 0.0005, 'output': 0.0015},
        
        'default': {'input': 0.001, 'output': 0.003}
    }
    
    def __init__(self, custom_pricing: Optional[Dict] = None):
        if custom_pricing:
            self.pricing_models = {**self.PRICING_MODELS, **custom_pricing}
        else:
            self.pricing_models = self.PRICING_MODELS.copy()
    
    def calculate_cost(self, 
                      model_name: str, 
                      input_tokens: int, 
                      output_tokens: int = 0) -> float:
        model_pricing = self.pricing_models.get(model_name, self.pricing_models['default'])
        
        input_cost = (input_tokens / 1000.0) * model_pricing['input']
        output_cost = (output_tokens / 1000.0) * model_pricing['output']
        
        return input_cost + output_cost
    
    def get_model_cost(self, model_name: str) -> Optional[Dict[str, float]]:
        return self.pricing_models.get(model_name)
    
    def add_model_pricing(self, model_name: str, input_price: float, output_price: float) -> None:
        self.pricing_models[model_name] = {
            'input': input_price,
            'output': output_price
        }


def create_default_calculator() -> CostCalculator:
    return CostCalculator()