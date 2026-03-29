# 优秀员工基因（Excellent Employee Genes）

> 本文档介绍 Simple Agent 的 5 个"优秀员工"增强模块，它们为 Agent 提供超越基础功能的增强能力。

---

## 概述

"优秀员工"基因模块是 Simple Agent 的增强层，位于 `simple_agent/core/` 目录下。它们在 `EfficientPlanStrategy` 中被集成，通过 `_enhance_output()` 方法自动触发。

**核心设计理念**：
- 不增加额外的 LLM 调用次数
- 基于任务内容智能触发
- 提供超出预期的用户体验

---

## 模块列表

| 模块 | 文件 | 核心能力 |
|------|------|---------|
| TrendInsightEngine | `trend_insight.py` | 趋势分析、预测、行动建议 |
| EmotionalIntelligence | `emotional_intelligence.py` | 情绪检测、语气调整、共情 |
| SurpriseEngine | `surprise_engine.py` | 意外发现、反直觉洞察、跨界关联 |
| ChartGenerator | `chart_generator.py` | ASCII 图表、数据可视化 |
| ExpertKnowledgeSystem | `expert_system.py` | 专家视角、领域框架、关键问题 |

---

## 1. TrendInsightEngine（趋势洞察引擎）

### 功能说明

分析主题的时间趋势，提供：
- 当前状态判断
- 趋势方向（上升/下降/平稳）
- 增长率计算
- 未来预测
- 行动建议
- 风险因素识别

### 触发条件

任务包含以下关键词时自动触发：

```python
trend_keywords = [
    "趋势", "动向", "发展", "未来", "预测", "走向", "变化",
    "增长", "下降", "上升", "行情", "走势", "前景",
    "trend", "forecast", "prediction", "future", "development"
]
```

### 使用示例

```python
from simple_agent.core.trend_insight import TrendInsightEngine, analyze_trend

# 方式1：便捷函数
report = analyze_trend("AI行业发展")

# 方式2：完整API
engine = TrendInsightEngine()
insight = engine.analyze(
    topic="量子计算市场",
    search_results=[{"snippet": "快速增长...", "title": "..."}]
)
print(engine.format_report(insight))
```

### 输出示例

```
# 📊 AI行业发展 趋势分析报告

**分析时间**: 2026-03-29
**置信度**: 80%

---

## 当前状态
快速发展中

## 趋势判断
📈 上升趋势 (增长率: +15.0%)

## 未来预测
预计AI行业在未来3-6个月将继续保持增长态势，建议提前布局相关资源和能力。

💡 **关键洞察**：AI行业正处于快速发展的窗口期，抓住当前机会可获得先发优势。

✅ **建议行动**：
1. 立即投入资源，抢占市场先机
2. 建立核心能力护城河
3. 寻找合作伙伴，扩大影响力

## ⚠️ 风险提示
- 竞争加剧可能导致利润率下降
- 资源短缺可能限制发展速度
```

### 配置选项

无配置文件，通过构造参数调整：

```python
# 默认置信度
engine = TrendInsightEngine()
# historical_data: Dict = {}  # 可注入历史数据
```

---

## 2. EmotionalIntelligence（情绪智能模块）

### 功能说明

检测用户输入的情绪状态，自动调整响应语气：
- 6 种情绪类型识别（焦虑、兴奋、困惑、疲惫、好奇、挫败）
- 语气自动调整（开场白、结构、避免词汇）
- 共情表达
- 个性化响应

### 触发条件

通过情绪关键词自动检测：

| 情绪类型 | 关键词示例 |
|---------|-----------|
| 焦虑 | 担心、焦虑、害怕、紧张、压力、worried |
| 兴奋 | 兴奋、期待、激动、太好了、excited |
| 困惑 | 困惑、迷茫、不懂、不明白、confused |
| 疲惫 | 累、疲惫、倦怠、没精神、tired |
| 好奇 | 好奇、想知道、探索、学习、curious |
| 挫败 | 烦、恼火、不满、失望、frustrated |

### 使用示例

```python
from simple_agent.core.emotional_intelligence import (
    EmotionalIntelligence,
    EmotionType,
    detect_and_adjust
)

# 方式1：便捷函数（检测 + 调整 + 共情）
adjusted = detect_and_adjust(
    user_input="我很担心这个项目能不能按时完成",
    response="项目进度正常，预计可以按时完成。"
)

# 方式2：完整API
ei = EmotionalIntelligence()

# 检测情绪
context = ei.detect_emotion("我很焦虑，不知道该怎么办")
print(context.primary_emotion)  # EmotionType.ANXIOUS
print(context.confidence)       # 0.75

# 调整语气
adjusted = ei.adjust_tone(response, EmotionType.ANXIOUS)

# 添加共情
final = ei.add_empathy(adjusted, EmotionType.ANXIOUS)
```

### 语气调整规则

| 情绪 | 语气风格 | 开场白示例 | 避免词汇 |
|------|---------|-----------|---------|
| 焦虑 | 安心、具体、有方案 | "理解您的担心，别担心，让我帮您理清思路" | "可能"、"也许" |
| 兴奋 | 共鸣、扩展、更多可能 | "太棒了！这个方向很有潜力！" | "但是"、"不过" |
| 困惑 | 清晰、结构化、举例 | "让我用简单的话解释：" | "复杂"、"深入" |
| 疲惫 | 简洁、直接、关键信息 | "简单来说：核心要点：" | "详细"、"全面" |
| 好奇 | 深度、扩展、有趣细节 | "这个问题很有意思！" | "一句话"、"快速" |
| 挫败 | 共情、解决方案、希望 | "我理解您的感受，让我帮您找到突破口" | "应该"、"建议" |

### 配置选项

通过 `user_context` 实现个性化：

```python
ei.personalize(response, {
    "prefers_concise": True,     # 简洁偏好
    "interests": ["AI", "创业"]   # 用户兴趣
})
```

---

## 3. SurpriseEngine（惊喜引擎）

### 功能说明

在响应中添加超出预期的元素：
- 意外事实（Surprising Facts）
- 反直觉洞察（Counter-Intuitive Insights）
- 跨领域关联（Hidden Connections）
- 延伸思考问题（Unexpected Questions）
- 创意替代方案

### 触发条件

**随机触发**：约 30% 概率自动添加惊喜元素。

```python
# 在 EfficientPlanStrategy 中
if random.random() < 0.3:
    output = self._surprise_engine.add_surprise(output, task)
```

### 使用示例

```python
from simple_agent.core.surprise_engine import SurpriseEngine, add_surprise_element

# 方式1：便捷函数
enhanced = add_surprise_element(
    response="量子计算正在快速发展...",
    topic="量子计算"
)

# 方式2：完整API
engine = SurpriseEngine()

# 添加惊喜元素
enhanced = engine.add_surprise(response, topic="AI", user_interests=["科技"])

# 生成创意替代方案
alternatives = engine.generate_creative_alternative("产品定位")

# 添加故事元素
story_enhanced = engine.add_story_element(response)
```

### 意外事实库

预置的事实库按领域分类：

| 领域 | 事实示例 |
|------|---------|
| AI | AI每天产生的数据量超过人类历史上所有图书的总和 |
| 科技 | 摩尔定律的终结可能带来计算范式的革命性变化 |
| 商业 | 数字化转型失败率高达70%，但成功者回报率超300% |

### 反直觉洞察

| 关键词 | 洞察 |
|--------|------|
| 效率 | 追求极致效率反而可能降低创新力 |
| 增长 | 快速增长往往伴随着更大的崩溃风险 |
| 规划 | 过度规划会限制应对不确定性的能力 |

### 跨领域关联

预置的跨界发现：

| 领域1 | 领域2 | 关联发现 |
|-------|-------|---------|
| 生物学 | 计算机 | 神经网络设计灵感来自生物神经元，但已超越生物学限制 |
| 经济学 | 物理学 | 市场波动模型与物理学湍流理论惊人相似 |
| 心理学 | AI | AI学习过程与人类婴儿学习机制有深刻一致性 |

### 输出示例

```
量子计算正在快速发展，预计5年内突破经典计算机极限...

💡 **意外发现**：量子计算可能在5年内突破经典计算机的极限

---

🤔 **反直觉思考**：追求极致效率反而可能降低创新力

---

🔗 **跨界发现**：市场波动的数学模型与物理学中的湍流理论惊人地相似

---

❓ **延伸思考**：如果量子计算完全相反，会发生什么？
```

---

## 4. ChartGenerator（图表生成器）

### 功能说明

生成 ASCII 文本图表，用于数据可视化：
- 趋势图（TREND）
- 对比图（COMPARISON）
- 分布图（DISTRIBUTION）
- 时间线（TIMELINE）
- 柱状图（BAR）
- 饼图（PIE）

### 触发条件

**数据检测**：当工具结果包含数值数据时自动生成。

```python
# 从搜索结果提取数值数据
pattern = r'([^:：]+)[：:]\s*([\d.]+)[%亿万]?'
matches = re.findall(pattern, output)
# 匹配 >= 3 个数值时生成图表
```

### 使用示例

```python
from simple_agent.core.chart_generator import (
    ChartGenerator, ChartData, ChartType,
    render_chart, quick_trend_chart
)

# 方式1：快速趋势图
chart = quick_trend_chart(
    values=[10, 15, 20, 25, 30],
    labels=["1月", "2月", "3月", "4月", "5月"],
    title="用户增长趋势"
)

# 方式2：完整API
generator = ChartGenerator(width=40, height=10)

data = ChartData(
    labels=["产品A", "产品B", "产品C"],
    values=[85, 60, 45],
    title="产品对比",
    unit="%"
)

# 指定类型
chart = generator.generate(data, ChartType.COMPARISON)

# 自动检测最佳类型
chart = generator.generate(data)  # 自动选择 COMPARISON
```

### 图表类型选择

| 条件 | 图表类型 |
|------|---------|
| 时间标签（月/周/日/年） | TREND |
| 2-5 个数据点 | COMPARISON |
| > 5 个数据点 | DISTRIBUTION |
| 其他 | BAR |

### 输出示例

**趋势图**：
```
📈 用户增长趋势

1月    |░░░░░░░░░░░░░░░░░░░░ 10.0 🔻最低
2月    |▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓ 15.0
3月    |▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓ 20.0
4月    |▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓ 25.0
5月    |████████████████████████ 30.0 🔺最高

趋势判断: 上升趋势 📈
```

**对比图**：
```
📊 产品对比

🟢 产品A    │████████████████████ 85.0%
🟡 产品B    │████████████ 60.0%
🔴 产品C    │████████ 45.0%

对比分析:
  最高: 产品A (85.0)
  最低: 产品C (45.0)
```

### 配置选项

```python
generator = ChartGenerator(
    width=40,   # 图表宽度（字符数）
    height=10   # 图表高度（行数）
)
```

---

## 5. ExpertKnowledgeSystem（专家知识系统）

### 功能说明

提供领域专家视角的分析框架：
- 8 大专家领域
- 专家画像（背景、视角、框架）
- 关键问题引导
- 常见误区提醒

### 触发条件

任务包含以下关键词时自动触发：

```python
expert_keywords = [
    "架构", "技术选型", "商业模式", "投资", "创业",
    "产品", "AI应用", "职业规划", "战略", "竞争"
]
```

### 专家领域

| 领域 | 专家名称 | 核心框架 |
|------|---------|---------|
| TECHNOLOGY | 技术架构师 | 技术雷达、ADR、演进式架构 |
| BUSINESS | 商业战略顾问 | 商业模式画布、蓝海战略、增长飞轮 |
| AI | AI研究员 | AI能力评估矩阵、人机协作设计 |
| STARTUP | 连续创业者 | 精益创业、MVP验证、PMF诊断 |
| CAREER | 职业发展教练 | 职业锚模型、T型人才发展 |
| FINANCE | 金融专家 | 估值模型、风险评估 |
| MARKETING | 营销专家 | 获客漏斗、品牌定位 |
| PRODUCT | 产品专家 | 用户旅程、需求优先级 |

### 使用示例

```python
from simple_agent.core.expert_system import (
    ExpertKnowledgeSystem, ExpertDomain,
    get_expert_analysis
)

# 方式1：便捷函数
prompt = get_expert_analysis("如何设计高并发系统架构？")

# 方式2：完整API
system = ExpertKnowledgeSystem()

# 自动检测领域
domain = system.detect_domain("我的创业项目应该如何定位？")
# → ExpertDomain.STARTUP

# 获取专家画像
expert = system.get_expert(ExpertDomain.AI)
print(expert.background)    # "顶级AI实验室研究员..."
print(expert.frameworks)    # ["AI能力评估矩阵", ...]
print(expert.key_questions) # ["这个AI应用是否解决了真实问题？", ...]

# 生成专家Prompt
prompt = system.get_expert_prompt(
    domain=ExpertDomain.TECHNOLOGY,
    task="如何选择微服务框架？"
)
```

### 专家 Prompt 结构

```text
你现在是一位技术架构师。

背景：15年技术架构经验，主导过多个千万级用户系统

分析视角：技术选型要考虑团队能力、业务阶段、长期演进

核心框架：
- 技术债务评估矩阵
- 架构决策记录(ADR)
- 演进式架构设计
- 技术雷达评估

在回答以下问题时，请：
1. 使用你的专业框架进行分析
2. 提出关键追问
3. 给出专业建议
4. 避免常见误区

避免的模式：
- 盲目追求新技术
- 忽视团队能力
- 过度设计

---

问题/任务：如何选择微服务框架？

请以技术架构师的视角，给出深度分析和建议：
```

### 输出示例（集成到响应）

```
...（原有响应内容）

---
## 🎯 技术架构师视角的关键问题

- 这个技术选择3年后会怎样？
- 团队学习成本是否合理？
- 是否过早优化？
- 扩展性和复杂度的平衡点在哪？
```

---

## 集成方式

所有 5 个模块在 `EfficientPlanStrategy` 中统一集成：

```python
# simple_agent/core/efficient_strategy.py

class EfficientPlanStrategy(ExecutionStrategy):
    def __init__(self):
        # "优秀员工"基因组件
        self._trend_engine = TrendInsightEngine()
        self._surprise_engine = SurpriseEngine()
        self._emotional_intelligence = EmotionalIntelligence()
        self._chart_generator = ChartGenerator()
        self._expert_system = ExpertKnowledgeSystem()

    def _enhance_output(self, task, output, tool_results, verbose):
        # 1. 情绪检测与语气调整
        emotion_ctx = self._emotional_intelligence.detect_emotion(task)
        if emotion_ctx.primary_emotion != EmotionType.NEUTRAL:
            output = self._emotional_intelligence.add_empathy(...)

        # 2. 趋势洞察增强（趋势类查询）
        if self._is_trend_query(task):
            trend_insight = self._trend_engine.analyze(task, search_results)
            output += self._format_trend_insight(trend_insight)

        # 3. 专家视角（技术/商业等专业查询）
        if self._needs_expert_view(task):
            domain = self._expert_system.detect_domain(task)
            output += self._format_expert_questions(domain)

        # 4. 图表生成（有数据时）
        chart_data = self._extract_chart_data(tool_results, task)
        if chart_data:
            output += self._chart_generator.generate(chart_data)

        # 5. 惊喜元素（30%概率）
        if random.random() < 0.3:
            output = self._surprise_engine.add_surprise(output, task)

        return output
```

---

## 最佳实践

### 1. 模块组合使用

各模块可独立使用，也可组合：

```python
# 情绪 + 专家组合
ei = EmotionalIntelligence()
expert = ExpertKnowledgeSystem()

emotion = ei.detect_emotion(user_input)
domain = expert.detect_domain(user_input)

response = expert.get_expert_prompt(domain, task)
response = ei.adjust_tone(response, emotion.primary_emotion)
```

### 2. 自定义扩展

可扩展专家库或惊喜事实：

```python
# 添加自定义专家
class MyExpertSystem(ExpertKnowledgeSystem):
    def _initialize_experts(self):
        experts = super()._initialize_experts()
        experts[ExpertDomain.HEALTH] = ExpertProfile(
            domain=ExpertDomain.HEALTH,
            name="健康管理专家",
            background="...",
            frameworks=["..."],
            key_questions=["..."],
            avoid_patterns=["..."]
        )
        return experts
```

### 3. 条件控制

精确控制触发条件：

```python
# 只在特定场景启用
if "商业模式" in task:
    output += self._format_expert_questions(ExpertDomain.BUSINESS)

# 控制惊喜概率
if user.is_vip:
    surprise_prob = 0.5  # VIP用户更多惊喜
```

---

## 性能影响

| 模块 | 计算开销 | LLM调用 |
|------|---------|---------|
| TrendInsightEngine | 低（关键词匹配） | 0 |
| EmotionalIntelligence | 低（关键词匹配） | 0 |
| SurpriseEngine | 低（随机选择） | 0 |
| ChartGenerator | 低（文本渲染） | 0 |
| ExpertKnowledgeSystem | 低（关键词匹配） | 0 |

**总计**：不增加额外的 LLM 调用，纯文本处理开销极小。

---

## 文件位置

```
simple_agent/core/
├── trend_insight.py          # TrendInsightEngine
├── emotional_intelligence.py # EmotionalIntelligence
├── surprise_engine.py        # SurpriseEngine
├── chart_generator.py        # ChartGenerator
├── expert_system.py          # ExpertKnowledgeSystem
└── efficient_strategy.py     # 集成入口
```

---

## 更新日志

| 版本 | 日期 | 更新内容 |
|------|------|---------|
| 1.0 | 2026-03-29 | 初始版本，5个基因模块集成 |

---

## 相关文档

- [质量反思机制](./QUALITY_REFLECTION_MECHANISM.md) - 代码质量门禁
- [架构指南](./ARCHITECTURE_GUIDE.md) - 整体架构说明
- [核心层 CLAUDE.md](../simple_agent/core/CLAUDE.md) - 核心层开发规范