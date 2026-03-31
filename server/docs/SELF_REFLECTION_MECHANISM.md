# Self-Reflection 机制设计

> 核心原则：不针对特定问题打补丁，而是构建通用的自反馈循环

## 问题分析

### 当前方案的局限性

| 方案 | 问题 |
|------|------|
| 工具描述 + Few-shot | 需要预知所有问题模式 |
| `_simplify_query` 硬编码规则 | 只能处理已知的冗余模式 |
| 在 prompt 中写规则 | 每个 Agent 都要重复 |

### 本质问题

```
问题特定 → 无法复用
规则硬编码 → 无法自适应
```

## 通用机制设计

### 核心思想：Self-Reflection Loop

```
执行工具 → 评估结果质量 → 低质量则调整参数重试
```

**关键**：评估标准是通用的，不是问题特定的。

### 通用质量评估标准

```python
class ResultQualityEvaluator:
    """通用结果质量评估器"""

    def evaluate(self, tool_name: str, result: ToolResult, context: dict) -> QualityScore:
        """
        通用评估维度（适用于任何工具）：

        1. 相关性 (relevance)
           - 结果是否与原始问题相关？
           - 通过语义相似度或关键词匹配评估

        2. 完整性 (completeness)
           - 结果是否包含预期的信息类型？
           - 搜索结果应该有 URL、标题、摘要
           - 代码结果应该可执行

        3. 可信度 (credibility)
           - 来源是否可靠？
           - 搜索结果是否有权威域名

        4. 时效性 (timeliness)
           - 数据是否是最新的？
           - 时间戳是否合理
        """
        pass
```

### 重试策略（通用）

```python
class RetryStrategy:
    """通用重试策略"""

    def suggest_adjustment(self, tool_name: str, original_args: dict,
                           quality_score: QualityScore) -> dict:
        """
        根据质量评估建议参数调整

        通用策略（不针对特定问题）：

        1. 如果相关性低：
           - 简化查询词（移除修饰词）
           - 尝试不同的关键词组合

        2. 如果完整性低：
           - 增加 max_results
           - 启用 fetch_content

        3. 如果可信度低：
           - 使用 allowed_domains 限制权威来源
           - 使用 aggregate 模式交叉验证

        4. 如果时效性低：
           - 添加时间限定词
           - 检查数据时间戳
        """
        pass
```

## 实现方案

### 方案 1：工具层自反思

```python
class WebSearchTool(BaseTool):
    def execute(self, query: str, **kwargs) -> ToolResult:
        # 第一次执行
        result = self._do_search(query, **kwargs)

        # 通用质量评估
        quality = self._evaluate_quality(result, query)

        # 如果质量低，尝试调整
        if quality.score < 0.6:
            adjusted_args = self._suggest_adjustment(query, kwargs, quality)
            if adjusted_args:
                result = self._do_search(**adjusted_args)

        return result

    def _evaluate_quality(self, result: ToolResult, original_query: str) -> QualityScore:
        """通用质量评估"""
        # 1. 相关性：结果内容与查询的语义相关性
        relevance = self._calc_relevance(result.output, original_query)

        # 2. 完整性：是否有完整的搜索结果结构
        completeness = 1.0 if self._has_complete_structure(result) else 0.5

        # 3. 可信度：是否来自权威来源
        credibility = self._calc_credibility(result)

        # 4. 时效性：数据是否最新
        timeliness = self._calc_timeliness(result)

        return QualityScore(
            relevance=relevance,
            completeness=completeness,
            credibility=credibility,
            timeliness=timeliness
        )
```

### 方案 2：Agent 层自反思

```python
class Agent:
    def _execute_tool_with_reflection(self, tool_name: str, args: dict) -> ToolResult:
        """带自反思的工具执行"""
        result = self._execute_tool(tool_name, args)

        # 让 LLM 评估结果质量
        quality = self._llm_evaluate_quality(result, args)

        if quality.needs_retry:
            # LLM 建议新的参数
            new_args = self._llm_suggest_adjustment(args, quality)
            result = self._execute_tool(tool_name, new_args)

        return result
```

### 方案 3：策略层自反思（推荐）

```python
class EfficientPlanStrategy:
    async def execute(self, agent, task: str, verbose: bool = False) -> ExecutionResult:
        # 规划
        plan = await self._plan_tools(agent, task)

        # 执行工具
        tool_results = agent._execute_tools_parallel(plan.tool_calls)

        # === 自反思阶段 ===
        quality = self._evaluate_results_quality(tool_results, task)

        if quality.score < self.quality_threshold:
            # 自适应调整
            adjusted_plan = self._adjust_plan(plan, quality)
            new_results = agent._execute_tools_parallel(adjusted_plan.tool_calls)
            tool_results = self._merge_results(tool_results, new_results)

        # 综合
        output = await self._synthesize(agent, task, tool_results)
        return ExecutionResult(success=True, output=output)
```

## 通用 vs 特定对比

| 维度 | 特定方案（当前） | 通用方案（Self-Reflection） |
|------|----------------|---------------------------|
| 年份展开 | 硬编码 "26年→2026年" | 检测到歧义后自动澄清 |
| 去修饰词 | 硬编码规则列表 | 检测到相关性低后简化重试 |
| 模式选择 | 描述中说明使用场景 | 检测到无来源后切换模式 |
| 新问题 | 需要新增规则 | 自动适应 |

## 实施步骤

1. **Phase 1**: 实现 `ResultQualityEvaluator`
   - 通用质量评估逻辑
   - 相关性、完整性、可信度、时效性

2. **Phase 2**: 实现 `RetryStrategy`
   - 通用重试策略
   - 参数调整建议

3. **Phase 3**: 集成到 `EfficientPlanStrategy`
   - 工具执行后的自反思
   - 自适应重试

4. **Phase 4**: 移除硬编码规则
   - 清理 `_simplify_query` 中的特定规则
   - 清理工具描述中的特定示例

## 验证标准

```python
# 测试用例：新问题不需要修改代码

def test_adaptive_to_new_problems():
    """新问题应该自动适应，无需修改代码"""

    # 问题 1：年份缩写（之前需要硬编码规则）
    result1 = agent.run("26年AI趋势")
    assert "AI" in result1 and "2026" in result1

    # 问题 2：新的冗余模式（之前未见过）
    result2 = agent.run("帮我查一下那个啥北京今天天气啥的")
    assert "weather.com.cn" in result2

    # 问题 3：模糊查询（需要多轮澄清）
    result3 = agent.run("苹果")  # 公司还是水果？
    # 应该自动判断或询问澄清
```

## 总结

**No Code 的真正含义**：

```
不是"不写代码"，而是"不写问题特定的代码"
通过通用机制自适应，而不是硬编码规则
```

**Self-Reflection = 通用适应能力**