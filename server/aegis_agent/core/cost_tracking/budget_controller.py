from typing import Optional, Callable
from datetime import datetime
import threading


class BudgetController:
    def __init__(self, 
                 initial_budget: float = 100.0,
                 warning_threshold: float = 0.8,
                 critical_threshold: float = 0.95):
        self.initial_budget = initial_budget
        self.warning_threshold = warning_threshold
        self.critical_threshold = critical_threshold
        
        self.spent = 0.0
        self.lock = threading.Lock()
        self.alert_callbacks = []
        
        self.expense_log = []
    
    def add_cost(self, cost: float, description: str = "") -> bool:
        with self.lock:
            projected_spending = self.spent + cost
            
            if projected_spending > self.initial_budget:
                return False
            
            self.spent += cost
            self.expense_log.append({
                'timestamp': datetime.now(),
                'cost': cost,
                'description': description,
                'cumulative_spent': self.spent
            })
            
            budget_used_ratio = self.spent / self.initial_budget
            if budget_used_ratio >= self.critical_threshold:
                self._trigger_alert('critical', f'Budget critical: {budget_used_ratio:.2%} used')
            elif budget_used_ratio >= self.warning_threshold:
                self._trigger_alert('warning', f'Budget warning: {budget_used_ratio:.2%} used')
            
            return True
    
    def get_remaining_budget(self) -> float:
        with self.lock:
            return max(0.0, self.initial_budget - self.spent)
    
    def get_budget_utilization(self) -> float:
        with self.lock:
            if self.initial_budget == 0:
                return 1.0 if self.spent > 0 else 0.0
            return min(1.0, self.spent / self.initial_budget)
    
    def is_within_budget(self, additional_cost: float = 0.0) -> bool:
        with self.lock:
            return (self.spent + additional_cost) <= self.initial_budget
    
    def reset_budget(self, new_budget: Optional[float] = None) -> None:
        with self.lock:
            self.spent = 0.0
            if new_budget is not None:
                self.initial_budget = new_budget
            self.expense_log = []
    
    def add_alert_callback(self, callback: Callable) -> None:
        with self.lock:
            self.alert_callbacks.append(callback)
    
    def _trigger_alert(self, level: str, message: str) -> None:
        for callback in self.alert_callbacks:
            try:
                callback(level, message)
            except Exception:
                pass


_global_controller: Optional[BudgetController] = None
_controller_lock = threading.Lock()


def get_budget_controller() -> BudgetController:
    global _global_controller
    if _global_controller is None:
        with _controller_lock:
            if _global_controller is None:
                _global_controller = BudgetController()
    return _global_controller


def set_global_budget(budget: float) -> None:
    controller = get_budget_controller()
    controller.reset_budget(budget)