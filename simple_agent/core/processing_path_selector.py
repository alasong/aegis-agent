"""
Processing Path Selector - Routes tasks to appropriate processing paths based on complexity

This module provides the ProcessingPathSelector class that determines the appropriate
processing path (SIMPLE, MODERATE, or COMPLEX) based on task complexity estimation.
"""

from enum import Enum
from typing import Any, Optional, Dict
from dataclasses import dataclass

from .task_complexity_estimator import ComplexityLevel, TaskComplexityEstimator


class ProcessingPath(Enum):
    """
    Processing paths for task execution based on complexity level.
    
    Paths:
        SIMPLE: Direct execution with single agent
        MODERATE: Basic collaboration with multiple agents
        COMPLEX: Full collaboration with complex orchestration
    """
    SIMPLE = "simple"
    MODERATE = "moderate"
    COMPLEX = "complex"


@dataclass
class PathSelectionConfig:
    """
    Configuration for path selection rules.
    
    Attributes:
        simple_threshold: Maximum complexity score for SIMPLE path
        moderate_threshold: Maximum complexity score for MODERATE path
        path_strategies: Mapping from path to strategy name
    """
    simple_threshold: float = 0.35
    moderate_threshold: float = 0.75
    
    # Path to strategy mapping
    path_strategies: Optional[Dict[ProcessingPath, str]] = None
    
    def __post_init__(self):
        if self.path_strategies is None:
            self.path_strategies = {
                ProcessingPath.SIMPLE: "direct",
                ProcessingPath.MODERATE: "basic_collaboration",
                ProcessingPath.COMPLEX: "full_collaboration",
            }


class ProcessingPathSelector:
    """
    Selects appropriate processing path based on task complexity.
    
    This class uses a TaskComplexityEstimator to analyze task descriptions
    and routes them to the appropriate processing path:
        - SIMPLE: Single agent direct execution
        - MODERATE: Basic multi-agent collaboration
        - COMPLEX: Full orchestration with complex workflows
    
    Example:
        >>> selector = ProcessingPathSelector()
        >>> path = selector.select_path("Calculate 2+2")
        >>> print(path)  # ProcessingPath.SIMPLE
    """
    
    def __init__(
        self,
        complexity_estimator: Optional[TaskComplexityEstimator] = None,
        config: Optional[PathSelectionConfig] = None,
        fallback_enabled: bool = True
    ):
        """
        Initialize the path selector.
        
        Args:
            complexity_estimator: Estimator for task complexity (uses default if None)
            config: Path selection configuration (uses default if None)
            fallback_enabled: Whether to enable fallback mechanisms
        """
        self.complexity_estimator = complexity_estimator or TaskComplexityEstimator()
        self.config = config or PathSelectionConfig()
        self.fallback_enabled = fallback_enabled
    
    def select_path(self, task_description: str) -> ProcessingPath:
        """
        Select processing path based on task complexity.
        
        Args:
            task_description: Description of the task to process
            
        Returns:
            ProcessingPath: The selected processing path
            
        Raises:
            ValueError: If task description is empty
        """
        if not task_description or not task_description.strip():
            raise ValueError("Task description cannot be empty")
        
        complexity_level = self.complexity_estimator.estimate(task_description.strip())
        return self._map_complexity_to_path(complexity_level)
    
    def _map_complexity_to_path(self, complexity_level: ComplexityLevel) -> ProcessingPath:
        """
        Map complexity level to processing path.
        
        Args:
            complexity_level: The estimated complexity level
            
        Returns:
            ProcessingPath: The corresponding processing path
        """
        if complexity_level == ComplexityLevel.SIMPLE:
            return ProcessingPath.SIMPLE
        elif complexity_level == ComplexityLevel.MODERATE:
            return ProcessingPath.MODERATE
        else:  # COMPLEX
            return ProcessingPath.COMPLEX
    
    def get_strategy_for_path(self, path: ProcessingPath) -> str:
        """
        Get the strategy name for a given path.
        
        Args:
            path: The processing path
            
        Returns:
            str: The strategy name associated with the path
            
        Raises:
            ValueError: If path is not in configuration
        """
        if self.config.path_strategies is None:
            raise ValueError("Path strategies not configured")
        if path not in self.config.path_strategies:
            raise ValueError(f"Unknown path: {path}")
        return self.config.path_strategies[path]
    
    def select_with_metadata(self, task_description: str) -> Dict[str, Any]:
        """
        Select path and return detailed metadata.
        
        Args:
            task_description: Description of the task to process
            
        Returns:
            Dict containing:
                - path: Selected ProcessingPath
                - complexity_level: Estimated ComplexityLevel
                - score: Complexity score (0.0-1.0)
                - strategy: Strategy name for the path
        """
        metrics = self.complexity_estimator._calculate_metrics(task_description)
        complexity_level = self._classify_complexity(metrics.total_score)
        path = self._map_complexity_to_path(complexity_level)
        
        return {
            "path": path,
            "complexity_level": complexity_level,
            "score": metrics.total_score,
            "strategy": self.get_strategy_for_path(path),
            "word_count": metrics.word_count,
            "char_count": metrics.char_count,
        }
    
    def _classify_complexity(self, score: float) -> ComplexityLevel:
        """
        Classify complexity level based on score.
        
        Args:
            score: Complexity score (0.0-1.0)
            
        Returns:
            ComplexityLevel: The classified complexity level
        """
        if score <= self.config.simple_threshold:
            return ComplexityLevel.SIMPLE
        elif score <= self.config.moderate_threshold:
            return ComplexityLevel.MODERATE
        else:
            return ComplexityLevel.COMPLEX


def create_default_selector() -> ProcessingPathSelector:
    """
    Create a ProcessingPathSelector with default configuration.
    
    Returns:
        ProcessingPathSelector: Configured with default thresholds
    """
    return ProcessingPathSelector()


def create_selector_with_config(config: PathSelectionConfig) -> ProcessingPathSelector:
    """
    Create a ProcessingPathSelector with custom configuration.
    
    Args:
        config: Custom path selection configuration
        
    Returns:
        ProcessingPathSelector: Configured with provided settings
    """
    return ProcessingPathSelector(config=config)
