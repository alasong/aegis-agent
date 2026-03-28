from simple_agent.core.task_complexity_estimator import (
    TaskComplexityEstimator,
    ComplexityLevel,
    create_default_estimator
)


def test_create_estimator_with_default_configuration():
    estimator = create_default_estimator()
    
    assert estimator is not None
    assert hasattr(estimator, 'simple_threshold')
    assert hasattr(estimator, 'moderate_threshold')
    assert len(estimator.keyword_weights) > 0


def test_basic_metrics_calculation():
    estimator = create_default_estimator()
    
    metrics = estimator._calculate_metrics("hello world")
    
    assert metrics.word_count == 2
    assert metrics.char_count == 11


def test_simple_task_classification():
    estimator = create_default_estimator()
    
    simple_tasks = [
        "当前时间",
        "计算 2+2",
        "今天天气如何？",
        "什么是Python？"
    ]
    
    for task in simple_tasks:
        result = estimator.estimate(task)
        assert result in [ComplexityLevel.SIMPLE, ComplexityLevel.MODERATE], f"Task '{task}' should be simple or moderate"


def test_complex_task_classification():
    estimator = create_default_estimator()
    
    complex_tasks = [
        "开发一个完整的电商系统架构",
        "设计高性能分布式数据库系统",
        "构建自动化测试和部署流水线",
        "实现机器学习模型训练和优化系统"
    ]
    
    for task in complex_tasks:
        result = estimator.estimate(task)
        assert result in [ComplexityLevel.MODERATE, ComplexityLevel.COMPLEX], f"Task '{task}' should be moderate or complex"


def test_keyword_scoring():
    estimator = TaskComplexityEstimator()
    
    simple_score = estimator._calculate_keyword_score("计算两个数的和")
    
    complex_score = estimator._calculate_keyword_score("设计系统架构")
    
    assert complex_score >= simple_score


def test_edge_cases():
    estimator = create_default_estimator()
    
    result = estimator.estimate("")
    assert isinstance(result, ComplexityLevel)
    
    result = estimator.estimate("hi")
    assert isinstance(result, ComplexityLevel)
    
    long_task = "开发 " + "复杂系统 " * 100
    result = estimator.estimate(long_task)
    assert isinstance(result, ComplexityLevel)