from simple_agent.core.cost_tracking.budget_controller import BudgetController, get_budget_controller, set_global_budget


def test_create_budget_controller_with_default_configuration():
    controller = BudgetController()
    
    assert controller is not None
    assert controller.initial_budget == 100.0
    assert controller.warning_threshold == 0.8
    assert controller.critical_threshold == 0.95
    assert controller.spent == 0.0


def test_add_cost_within_budget():
    controller = BudgetController(initial_budget=10.0)
    
    result = controller.add_cost(5.0, "test expense")
    
    assert result is True
    assert controller.spent == 5.0
    assert len(controller.expense_log) == 1
    assert controller.expense_log[0]['cost'] == 5.0
    assert controller.expense_log[0]['description'] == "test expense"


def test_add_cost_exceeds_budget():
    controller = BudgetController(initial_budget=10.0)
    
    result = controller.add_cost(15.0, "excessive expense")
    
    assert result is False
    assert controller.spent == 0.0


def test_get_remaining_budget():
    controller = BudgetController(initial_budget=10.0)
    controller.add_cost(3.0, "some expense")
    
    remaining = controller.get_remaining_budget()
    
    assert remaining == 7.0


def test_get_budget_utilization():
    controller = BudgetController(initial_budget=10.0)
    controller.add_cost(7.0, "expense")
    
    utilization = controller.get_budget_utilization()
    
    assert utilization == 0.7


def test_is_within_budget():
    controller = BudgetController(initial_budget=10.0)
    controller.add_cost(6.0, "existing expense")
    
    within_budget = controller.is_within_budget(3.0)
    assert within_budget is True
    
    within_budget = controller.is_within_budget(5.0)
    assert within_budget is False


def test_warning_threshold():
    alerts_received = []
    
    def alert_callback(level, message):
        alerts_received.append((level, message))
    
    controller = BudgetController(initial_budget=10.0, warning_threshold=0.5, critical_threshold=0.8)
    controller.add_alert_callback(alert_callback)
    
    controller.add_cost(6.0, "expense causing warning")
    
    assert len(alerts_received) == 1
    assert alerts_received[0][0] == 'warning'


def test_critical_threshold():
    alerts_received = []
    
    def alert_callback(level, message):
        alerts_received.append((level, message))
    
    controller = BudgetController(initial_budget=10.0, warning_threshold=0.5, critical_threshold=0.8)
    controller.add_alert_callback(alert_callback)
    
    controller.add_cost(8.5, "expense causing critical alert")
    
    assert len(alerts_received) == 1
    assert alerts_received[0][0] == 'critical'


def test_reset_budget():
    controller = BudgetController(initial_budget=10.0)
    controller.add_cost(5.0, "expense")
    
    controller.reset_budget(20.0)
    
    assert controller.spent == 0.0
    assert controller.initial_budget == 20.0
    assert len(controller.expense_log) == 0


def test_global_budget_controller():
    set_global_budget(50.0)
    
    controller = get_budget_controller()
    
    assert controller.initial_budget == 50.0
    assert controller.spent == 0.0
    
    controller.add_cost(10.0, "global expense")
    
    assert controller.spent == 10.0