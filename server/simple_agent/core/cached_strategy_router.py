from typing import Optional, Any
from .strategy_router import StrategyRouter, StrategyResult
from .cache.task_decision_cache import TaskDecisionCache, create_default_cache

class CachedStrategyRouter(StrategyRouter):
    """带缓存的策略路由器"""
    
    def __init__(
        self,
        agent_pool=None,
        llm=None,
        complexity_thresholds=None,
        cache: Optional[TaskDecisionCache] = None,
        enable_cache: bool = True
    ):
        super().__init__(agent_pool, llm, complexity_thresholds)
        self.cache = cache or create_default_cache()
        self.enable_cache = enable_cache
    
    async def route(self, task: str) -> StrategyResult:
        """
        路由任务到最优策略，使用缓存避免重复分析
        
        Args:
            task: 任务描述
            
        Returns:
            StrategyResult: 决策结果
        """
        if not self.enable_cache:
            # 缓存禁用，直接调用父类方法
            return await super().route(task)
        
        # 尝试从缓存获取
        cached_result = self.cache.get(task)
        if cached_result is not None:
            # 缓存命中
            return cached_result
        
        # 缓存未命中，执行完整分析
        result = await super().route(task)
        
        # 缓存结果
        self.cache.set(task, result)
        
        return result
    
    def get_cache_stats(self) -> dict:
        """获取缓存统计信息"""
        return self.cache.get_stats() if hasattr(self.cache, 'get_stats') else {}
    
    def clear_cache(self) -> None:
        """清空缓存"""
        self.cache.clear()

def create_cached_strategy_router(**kwargs) -> CachedStrategyRouter:
    """创建带缓存的策略路由器"""
    return CachedStrategyRouter(**kwargs)