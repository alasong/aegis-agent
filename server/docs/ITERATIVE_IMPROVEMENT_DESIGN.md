# 迭代改进循环设计

> 核心原则：反思必须有对应的改进动作，否则是空转

---

## 问题分析

### 当前 Self-Reflection 的局限

```python
# 当前流程（efficient_strategy.py:396-478）
async def _self_reflect(...):
    # 1. 评估质量
    quality = self._quality_evaluator.evaluate(...)
    
    # 2. 如果质量低，尝试重试一次
    if quality.needs_retry:
        adjusted = self._retry_strategy.suggest_adjustment(...)
        new_results = agent._execute_tools_parallel(new_tool_calls)
    
    # 3. 返回结果（无论是否改进）
    return tool_results
```

**问题**：
1. **只重试一次** - 没有迭代循环
2. **改进动作固定** - 硬编码规则（增加结果数、简化查询）
3. **不学习** - 每次从零开始，不积累经验
4. **无终止条件** - 改进后不重新评估

---

## 新设计：迭代改进循环

### 核心概念

```
┌─────────────────────────────────────────────────────────┐
│                  迭代改进循环                             │
│                                                         │
│   ┌─────────┐    ┌─────────┐    ┌─────────┐           │
│   │  评估   │ →  │  改进   │ →  │  执行   │            │
│   └────┬────┘    └─────────┘    └────┬────┘           │
│        │                              │                 │
│        └──────────────────────────────┘                 │
│                    ↑                                     │
│              未达标则循环                                 │
│                                                         │
│   终止条件：达标 OR 最大迭代次数 OR 无法改进              │
└─────────────────────────────────────────────────────────┘
```

### 关键区别

| 维度 | 当前 Self-Reflection | 迭代改进循环 |
|------|---------------------|-------------|
| 迭代次数 | 1次 | 多次（直到达标） |
| 改进动作 | 硬编码规则 | LLM智能生成 |
| 学习能力 | 无 | 经验积累 |
| 终止条件 | 无 | 达标/最大次数/无法改进 |
| 反思结果 | 报告问题 | 改进后的结果 |

---

## 实现方案

### 1. Improver 类（替代 RetryStrategy）

```python
class Improver:
    """
    迭代改进器
    
    核心职责：
    1. 分析当前状态的问题
    2. 生成具体的改进动作（而非固定规则）
    3. 记录改进历史，避免重复尝试
    """
    
    def __init__(self, llm_client=None):
        self.llm_client = llm_client
        self.improvement_history = []  # 改进历史
    
    async def analyze_and_suggest(
        self,
        task: str,
        current_result: Any,
        quality_score: QualityScore,
        available_tools: List[str],
        history: List[Dict]  # 之前的尝试
    ) -> Optional[ImprovementAction]:
        """
        分析问题并生成改进动作
        
        使用LLM智能生成，而非硬编码规则
        """
        if quality_score.score >= 0.8:
            return None  # 已达标，无需改进
        
        # 让LLM分析问题并建议改进
        prompt = f"""任务：{task}

当前结果质量：
- 相关性：{quality_score.relevance:.2f}
- 完整性：{quality_score.completeness:.2f}
- 可信度：{quality_score.credibility:.2f}
- 时效性：{quality_score.timeliness:.2f}

问题：{quality_score.issues()}

已尝试的改进：{history}

可用工具：{available_tools}

请生成一个具体的改进动作：
1. 分析问题根因
2. 建议具体的改进措施（调整参数、换工具、细化查询等）
3. 预期改进效果

输出JSON：
{{
    "root_cause": "问题根因",
    "action_type": "retry|switch_tool|refine_query|abort",
    "action_params": {{...}},
    "expected_improvement": "预期效果"
}}
"""
        response = await self.llm_client.chat([{"role": "user", "content": prompt}])
        return self._parse_action(response)
    
    def record_improvement(self, action: ImprovementAction, result: Any, quality: QualityScore):
        """记录改进历史，避免重复尝试"""
        self.improvement_history.append({
            "action": action,
            "result_quality": quality.score,
            "timestamp": time.time()
        })
```

### 2. ImprovementAction 类

```python
@dataclass
class ImprovementAction:
    """改进动作"""
    action_type: str  # retry, switch_tool, refine_query, abort
    action_params: Dict[str, Any]
    root_cause: str
    expected_improvement: str
    
    def is_valid(self) -> bool:
        """动作是否有效（避免无效重试）"""
        return self.action_type != "abort"
    
    def is_different_from(self, history: List[Dict]) -> bool:
        """是否与历史动作不同（避免重复尝试）"""
        for h in history:
            if h["action"].action_type == self.action_type:
                if h["action"].action_params == self.action_params:
                    return False
        return True
```

### 3. IterativeImprovementLoop 类

```python
class IterativeImprovementLoop:
    """
    迭代改进循环
    
    流程：
    1. 评估当前状态
    2. 如果达标，返回结果
    3. 如果未达标，生成改进动作
    4. 执行改进
    5. 重新评估
    6. 循环直到达标或无法改进
    """
    
    MAX_ITERATIONS = 3  # 最大迭代次数
    
    def __init__(
        self,
        evaluator: ResultQualityEvaluator,
        improver: Improver,
        quality_threshold: float = 0.7
    ):
        self.evaluator = evaluator
        self.improver = improver
        self.quality_threshold = quality_threshold
    
    async def execute(
        self,
        agent,
        task: str,
        initial_result: Any,
        tool_name: str,
        verbose: bool = False
    ) -> Tuple[Any, QualityScore, List[Dict]]:
        """
        执行迭代改进循环
        
        Returns:
            (最终结果, 最终质量评分, 改进历史)
        """
        history = []
        current_result = initial_result
        
        for iteration in range(self.MAX_ITERATIONS):
            # Step 1: 评估
            quality = self.evaluator.evaluate(
                tool_name, current_result, task
            )
            
            if verbose:
                print(f"[改进循环] 迭代 {iteration+1}: 质量分数 {quality.score:.2f}")
            
            # Step 2: 检查终止条件
            if quality.score >= self.quality_threshold:
                if verbose:
                    print(f"[改进循环] 达标！最终分数: {quality.score:.2f}")
                return current_result, quality, history
            
            # Step 3: 生成改进动作
            action = await self.improver.analyze_and_suggest(
                task=task,
                current_result=current_result,
                quality_score=quality,
                available_tools=[t.__class__.__name__ for t in agent.tool_registry.get_all_tools()],
                history=history
            )
            
            # Step 4: 检查是否可改进
            if action is None or not action.is_valid():
                if verbose:
                    print(f"[改进循环] 无法进一步改进")
                return current_result, quality, history
            
            if not action.is_different_from(history):
                if verbose:
                    print(f"[改进循环] 避免重复尝试")
                return current_result, quality, history
            
            # Step 5: 执行改进
            if verbose:
                print(f"[改进循环] 执行改进: {action.action_type} - {action.root_cause}")
            
            improved_result = await self._execute_improvement(
                agent, tool_name, action, current_result
            )
            
            # Step 6: 记录历史
            self.improver.record_improvement(action, improved_result, quality)
            history.append({
                "iteration": iteration + 1,
                "action": action,
                "before_quality": quality.score,
                "after_result": improved_result
            })
            
            # Step 7: 更新当前结果，继续循环
            current_result = improved_result
        
        # 达到最大迭代次数
        final_quality = self.evaluator.evaluate(tool_name, current_result, task)
        return current_result, final_quality, history
    
    async def _execute_improvement(
        self,
        agent,
        tool_name: str,
        action: ImprovementAction,
        current_result: Any
    ) -> Any:
        """执行改进动作"""
        if action.action_type == "retry":
            # 重试工具（新参数）
            return agent._execute_tool(tool_name, action.action_params)
        
        elif action.action_type == "switch_tool":
            # 切换工具
            new_tool = action.action_params.get("new_tool")
            new_params = action.action_params.get("params", {})
            return agent._execute_tool(new_tool, new_params)
        
        elif action.action_type == "refine_query":
            # 细化查询（需要重新规划）
            # 这里触发重新规划，而非简单重试
            return await agent._replan_and_execute(action.action_params.get("refined_task"))
        
        else:
            return current_result
```

### 4. 集成到 EfficientPlanStrategy

```python
class EfficientPlanStrategy(ExecutionStrategy):
    
    def __init__(self, ...):
        # 替换 RetryStrategy 为 Improver
        self._improver = Improver(llm_client=None)  # 后续设置
        self._improvement_loop = IterativeImprovementLoop(
            evaluator=self._quality_evaluator,
            improver=self._improver,
            quality_threshold=0.7
        )
    
    async def _self_reflect(self, agent, task, tool_results, tool_calls, verbose):
        """使用迭代改进循环替代单次重试"""
        
        improved_results = []
        
        for i, (tc, result) in enumerate(tool_results):
            tool_name = tc.get("name", "")
            
            # 使用迭代改进循环
            final_result, final_quality, history = await self._improvement_loop.execute(
                agent=agent,
                task=task,
                initial_result=result,
                tool_name=tool_name,
                verbose=verbose
            )
            
            # 记录改进历史到经验
            if history:
                for h in history:
                    exp = Experience(
                        content=f"{tool_name}: {h['action'].root_cause}",
                        context=task,
                        result=f"改进效果: {h['before_quality']:.2f} → {final_quality.score:.2f}",
                        success=final_quality.score >= self._quality_threshold
                    )
                    agent.memory.add_experience(exp)
            
            improved_results.append((tc, final_result))
        
        return improved_results
```

---

## 验证标准

```python
def test_iterative_improvement():
    """测试迭代改进循环"""
    
    # 模拟初始质量低的情况
    initial_quality = QualityScore(relevance=0.3, completeness=0.5, credibility=0.6, timeliness=0.8)
    
    # 改进循环应该：
    # 1. 检测到质量低
    # 2. 生成改进动作
    # 3. 执行改进
    # 4. 重新评估
    # 5. 循环直到达标
    
    final_result, final_quality, history = await loop.execute(...)
    
    # 验证：最终质量应高于初始质量
    assert final_quality.score > initial_quality.score
    
    # 验证：有改进历史
    assert len(history) > 0
    
    # 验证：改进动作不重复
    actions = [h["action"].action_type for h in history]
    assert len(actions) == len(set(actions))
```

---

## 总结

| 维度 | 改进 |
|------|------|
| 迭代 | 从1次 → 多次循环 |
| 改进动作 | 从硬编码 → LLM智能生成 |
| 学习 | 从无 → 经验积累到Memory |
| 终止条件 | 从无 → 达标/最大次数/无法改进 |
| 去重 | 从无 → 避免重复尝试相同动作 |