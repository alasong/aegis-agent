from simple_agent.core.processing_path_selector import (
    ProcessingPathSelector,
    ProcessingPath,
    create_default_selector
)
from simple_agent.core.task_complexity_estimator import TaskComplexityEstimator


def test_create_selector_with_default_configuration():
    selector = create_default_selector()
    
    assert selector is not None
    assert selector.complexity_estimator is not None
    assert selector.fallback_enabled is True


def test_path_selection_for_different_complexities():
    estimator = TaskComplexityEstimator()
    selector = ProcessingPathSelector(complexity_estimator=estimator)
    
    simple_result = selector.select_path("当前时间")
    assert simple_result == ProcessingPath.SIMPLE
    
    complex_result = selector.select_path("开发一个完整的电商系统架构")
    assert complex_result in [ProcessingPath.MODERATE, ProcessingPath.COMPLEX]


def test_select_with_metadata():
    estimator = TaskComplexityEstimator()
    selector = ProcessingPathSelector(complexity_estimator=estimator)
    
    metadata = selector.select_with_metadata("当前时间")
    
    assert 'path' in metadata
    assert 'complexity_level' in metadata
    assert 'score' in metadata
    assert 'strategy' in metadata
    assert metadata['path'] == ProcessingPath.SIMPLE


def test_get_strategy_for_path():
    selector = ProcessingPathSelector()
    
    simple_strategy = selector.get_strategy_for_path(ProcessingPath.SIMPLE)
    moderate_strategy = selector.get_strategy_for_path(ProcessingPath.MODERATE)
    complex_strategy = selector.get_strategy_for_path(ProcessingPath.COMPLEX)
    
    assert simple_strategy == "direct"
    assert moderate_strategy == "basic_collaboration"
    assert complex_strategy == "full_collaboration"


def test_mapping_complexity_to_path():
    estimator = TaskComplexityEstimator()
    selector = ProcessingPathSelector(complexity_estimator=estimator)
    
    simple_path = selector._map_complexity_to_path(estimator.estimate("当前时间"))
    assert simple_path == ProcessingPath.SIMPLE
    
    complex_path = selector._map_complexity_to_path(estimator.estimate("开发系统架构"))
    assert complex_path in [ProcessingPath.MODERATE, ProcessingPath.COMPLEX]