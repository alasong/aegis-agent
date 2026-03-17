from enum import Enum
from dataclasses import dataclass
from typing import Dict, Optional
import re


class ComplexityLevel(Enum):
    SIMPLE = "simple"
    MODERATE = "moderate"
    COMPLEX = "complex"


@dataclass
class TaskComplexityMetrics:
    word_count: int
    char_count: int
    keyword_score: float
    length_score: float
    total_score: float


class TaskComplexityEstimator:
    def __init__(self, 
                 simple_threshold: float = 0.35,
                 moderate_threshold: float = 0.75,
                 keyword_weights: Optional[Dict[str, float]] = None):
        self.simple_threshold = simple_threshold
        self.moderate_threshold = moderate_threshold
        
        self.keyword_weights = keyword_weights or {
            "时间": -0.5,
            "日期": -0.5,
            "天气": -0.4,
            "计算": -0.3,
            
            "函数": 0.3,
            "代码": 0.4,
            "实现": 0.4,
            "创建": 0.3,
            "设计": 0.5,
            
            "架构": 1.0,
            "系统": 0.8,
            "优化": 0.7,
            "重构": 0.9,
            "分析": 0.7,
            "开发": 1.0,
            "构建": 0.8,
            "部署": 0.8,
            "集成": 1.0,
            "自动化": 0.8,
            "测试": 0.6,
            "安全": 0.7,
            "性能": 0.7,
            "监控": 0.7,
            "维护": 0.6,
            "复杂": 1.0,
            "高级": 0.9,
            "深入": 0.8,
            "全面": 0.8,
            "详细": 0.6,
            "完整": 0.8,
            "微服务": 1.0,
            "架构设计": 1.2,
            "系统架构": 1.1,
        }
    
    def estimate(self, task_description: str) -> ComplexityLevel:
        metrics = self._calculate_metrics(task_description)
        return self._classify_complexity(metrics.total_score)
    
    def _calculate_metrics(self, task_description: str) -> TaskComplexityMetrics:
        word_count = len(task_description.split())
        char_count = len(task_description)
        
        length_score = min(char_count / 100.0, 1.0)
        
        keyword_score = self._calculate_keyword_score(task_description)
        
        total_score = (length_score * 0.3 + keyword_score * 0.7)
        total_score = max(0.0, min(1.0, total_score))
        
        return TaskComplexityMetrics(
            word_count=word_count,
            char_count=char_count,
            keyword_score=keyword_score,
            length_score=length_score,
            total_score=total_score
        )
    
    def _calculate_keyword_score(self, task_description: str) -> float:
        score = 0.0
        text_lower = task_description.lower()
        
        for keyword, weight in self.keyword_weights.items():
            if keyword.lower() in text_lower:
                count = len(re.findall(re.escape(keyword.lower()), text_lower))
                score += weight * count
        
        max_positive = max(self.keyword_weights.values()) if self.keyword_weights else 1.0
        min_negative = min(self.keyword_weights.values()) if self.keyword_weights else -1.0
        
        score_range = max_positive - min_negative
        if score_range != 0:
            normalized = (score - min_negative) / score_range
        else:
            normalized = 0.5
        
        return max(0.0, min(1.0, normalized))
    
    def _classify_complexity(self, score: float) -> ComplexityLevel:
        if score <= self.simple_threshold:
            return ComplexityLevel.SIMPLE
        elif score <= self.moderate_threshold:
            return ComplexityLevel.MODERATE
        else:
            return ComplexityLevel.COMPLEX


def create_default_estimator() -> TaskComplexityEstimator:
    return TaskComplexityEstimator()