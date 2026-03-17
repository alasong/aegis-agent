from typing import Optional, List, Dict, Any
import json

from .budget_controller import BudgetController
from .cost_calculator import CostCalculator
from simple_agent.core.llm import LLM

class BudgetAwareLLM(LLM):
    """支持预算控制的LLM包装器"""
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        budget_controller: Optional[BudgetController] = None,
        cost_calculator: Optional[CostCalculator] = None
    ):
        super().__init__(api_key, model, base_url, timeout, max_retries)
        self.budget_controller = budget_controller or BudgetController()
        self.cost_calculator = cost_calculator or CostCalculator()
    
    def chat(self, messages: List[Dict], tools: Optional[List[Dict]] = None) -> Dict:
        """
        调用LLM并跟踪成本
        
        Args:
            messages: 对话历史
            tools: 可用工具列表
            
        Returns:
            LLM响应
            
        Raises:
            RuntimeError: 如果超出预算
        """
        # 估算输入成本
        input_tokens = self._estimate_tokens(messages, tools)
        estimated_cost = self.cost_calculator.calculate_cost(
            self.model, input_tokens, 0
        )
        
        # 检查预算
        if not self.budget_controller.is_within_budget(estimated_cost):
            raise RuntimeError(f"LLM调用超出预算限制。当前预算已用完。")
        
        # 调用LLM
        response = super().chat(messages, tools)
        
        # 计算实际成本
        actual_input_tokens = self._get_token_count_from_response(response, "prompt_tokens")
        actual_output_tokens = self._get_token_count_from_response(response, "completion_tokens")
        actual_cost = self.cost_calculator.calculate_cost(
            self.model, actual_input_tokens, actual_output_tokens
        )
        
        # 添加到预算
        self.budget_controller.add_cost(actual_cost, f"LLM call: {self.model}")
        
        return response
    
    def _estimate_tokens(self, messages: List[Dict], tools: Optional[List[Dict]] = None) -> int:
        """估算token数量（简化实现）"""
        # 这是一个简化的估算，实际应该使用tokenizer
        total_chars = 0
        for msg in messages:
            if isinstance(msg.get("content"), str):
                total_chars += len(msg["content"])
            elif isinstance(msg.get("content"), list):
                for item in msg["content"]:
                    if isinstance(item, dict) and "text" in item:
                        total_chars += len(item["text"])
        
        if tools:
            total_chars += len(json.dumps(tools))
        
        # 粗略估算：1 token ≈ 4 characters
        return max(1, total_chars // 4)
    
    def _get_token_count_from_response(self, response: Dict, key: str) -> int:
        """从响应中获取token计数"""
        try:
            # OpenAI格式
            if "usage" in response:
                return response["usage"].get(key, 0)
            
            # 其他格式
            return response.get("usage", {}).get(key, 0)
        except (KeyError, AttributeError):
            # 如果无法获取准确计数，使用估算
            return self._estimate_tokens([{"role": "assistant", "content": response.get("content", "")}])
    
    def get_budget_status(self) -> Dict[str, Any]:
        """获取预算状态"""
        return {
            "spent": self.budget_controller.spent,
            "remaining": self.budget_controller.get_remaining_budget(),
            "utilization": self.budget_controller.get_budget_utilization(),
            "within_budget": self.budget_controller.is_within_budget()
        }

def create_budget_aware_llm(**kwargs) -> BudgetAwareLLM:
    """创建预算感知的LLM"""
    return BudgetAwareLLM(**kwargs)