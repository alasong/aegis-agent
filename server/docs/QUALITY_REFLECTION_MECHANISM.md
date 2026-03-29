# 反思迭代与质量门禁机制

> 版本: 1.0 | 日期: 2026-03-29

---

## 概述

Simple Agent 通过两层质量保障机制提高代码输出质量：

1. **Prompt 层反思机制** - 在 LLM 提示词中引导反思
2. **代码层质量门禁** - 静态分析代码输出，添加质量提示

---

## 一、任务类型分类（T0-T9）

| 类型 | 名称 | 反思次数 | 适用场景 |
|------|------|----------|----------|
| **T0** | ARCHITECTURE | 3 | 架构设计、系统重构、模块拆分 |
| **T1** | CRITICAL_FIX | 2 | Bug 修复、核心逻辑修改、关键路径 |
| **T2** | SECURITY | 2 | 安全审计、认证授权、加密解密 |
| **T3** | DATA | 1 | 数据处理、数据库操作、SQL 查询 |
| **T4** | API | 1 | API 开发、接口修改、路由定义 |
| **T5** | NORMAL | 0 | 普通功能开发、一般性修改 |
| **T6** | UI | 0 | UI/前端修改、样式调整 |
| **T7** | TEST | 1 | 测试编写、测试修复 |
| **T8** | CONFIG | 0 | 配置文件修改、YAML/JSON |
| **T9** | FORMAT | 0 | 格式化、注释、文档更新 |

---

## 二、Prompt 层反思机制

### 2.1 反思触发规则

在 CLAUDE.md 全局规则中定义：

```markdown
<quality_reflection>
任务完成后，根据修改类型执行反思：

- T0/T1/T2: 反思 2-3 次，检查架构合理性、安全性
- T3/T4/T7: 反思 1 次，检查边界条件、错误处理
- T5/T6/T8/T9: 无需反思，直接输出
</quality_reflection>
```

### 2.2 反思流程

```
输出 → 分类 → 反思 → 修正 → 输出
         ↓
    T0-T2: 3 次反思循环
    T3-T4/T7: 1 次反思
    T5-T9: 无反思
```

### 2.3 反思内容

每次反思检查：

| 检查项 | 说明 |
|--------|------|
| **完整性** | 是否完成所有要求 |
| **边界条件** | 是否处理空值、异常 |
| **安全性** | 是否有安全隐患 |
| **可维护性** | 代码是否清晰易懂 |
| **测试覆盖** | 是否有对应测试 |

---

## 三、代码层质量门禁

### 3.1 CodeQualityGate 模块

位置: `simple_agent/swarm/quality/code_quality_gate.py`

### 3.2 检查类别

#### 安全检查

| 检查项 | 严重度 | 说明 |
|--------|--------|------|
| eval/exec 使用 | CRITICAL | 禁止动态执行代码 |
| SQL 拼接 | CRITICAL | 必须参数化查询 |
| 硬编码密钥 | CRITICAL | 禁止 API Key/密码硬编码 |
| 路径穿越 | HIGH | 禁止访问沙箱外路径 |
| 命令注入 | HIGH | 禁止拼接用户输入到命令 |

#### 边界检查

| 检查项 | 严重度 | 说明 |
|--------|--------|------|
| return 完整性 | HIGH | 函数是否有 return |
| 循环终止 | HIGH | 循环是否有退出条件 |
| 除零检查 | MEDIUM | 是否检查除数为零 |
| 空值处理 | MEDIUM | 是否处理 None/null |

#### 资源检查

| 检查项 | 严重度 | 说明 |
|--------|--------|------|
| 文件句柄 | HIGH | 是否正确关闭文件 |
| bare except | MEDIUM | 禁止无条件 catch |
| DB 连接 | HIGH | 是否关闭数据库连接 |

#### 风格检查

| 检查项 | 严重度 | 说明 |
|--------|--------|------|
| 类型注解 | LOW | 是否有类型提示 |
| 可变默认参数 | MEDIUM | 禁止 `def f(x=[])` |

### 3.3 严重度级别

```python
CRITICAL  # 必须修复，阻止输出
HIGH      # 建议修复，添加警告
MEDIUM    # 提示优化，可选修复
LOW       # 建议改进，不影响输出
```

### 3.4 使用示例

```python
from simple_agent.swarm.quality import CodeQualityGate, TaskType

gate = CodeQualityGate()
report = gate.check(code_output, TaskType.T1_CRITICAL_FIX)

if report.has_critical_issues():
    # 阻止输出或要求修复
    print(f"关键问题: {report.critical_issues}")
else:
    # 正常输出，添加警告提示
    if report.has_issues():
        print(f"质量提示: {report.to_summary()}")
```

---

## 四、集成位置

### 4.1 EfficientPlanStrategy

在 `efficient_strategy.py` 中集成：

```python
# Step 4: 事实检查 + 置信度门禁
fact_report = self._fact_checker.check(final_output)

# Step 5: 代码质量门禁（仅代码输出）
if self._contains_code(final_output):
    task_type = self._classify_task_type(task, final_output)
    quality_report = self._code_quality_gate.check(final_output, task_type)

    if quality_report.has_issues():
        warning = f"\n\n⚠️ **代码质量提示** - {quality_report.to_summary()}"
        final_output = final_output + warning
```

### 4.2 执行流程

```
用户输入 → 规划 → 工具执行 → 综合 → 事实检查 → 代码质量检查 → 输出
                                                        ↓
                                                   添加质量警告
```

---

## 五、效果评估

### 5.1 预期效果

| 维度 | 改进 |
|------|------|
| 安全性 | 消除 eval/exec、SQL 拼接等高危问题 |
| 边界处理 | 减少 None 引用、除零等边界错误 |
| 资源管理 | 减少文件/连接泄露 |
| 代码质量 | 提高可维护性、可读性 |

### 5.2 LLM 调用次数

| 任务类型 | 原流程 | 新流程 | 变化 |
|----------|--------|--------|------|
| T0-T2 | 2 次 | 2 次 | 无增加（反思在 LLM 内） |
| T3-T9 | 2 次 | 2 次 | 无增加 |
| 代码检查 | 0 次 | 0 次 | 静态分析，无 LLM |

---

## 六、配置参数

### 6.1 置信度阈值

```python
EfficientPlanStrategy(
    confidence_threshold=0.7  # 低于 70% 添加警告
)
```

### 6.2 质量门禁开关

```yaml
# configs/agents/cli.yaml
quality_gate:
  enabled: true
  strictness: normal  # strict | normal | loose
```

---

## 七、回归测试

修改质量门禁相关代码必须运行：

```bash
python3 -m pytest tests/test_deep_core.py tests/test_self_healing.py -v
python3 -m pytest tests/test_quality_assurance.py -v  # 质量保障测试
```

---

## 八、Non-goals

本机制不负责：

- 动态运行代码验证 → 由测试脚本负责
- 修复代码问题 → 由 LLM 根据提示修复
- 替代人工审查 → 仍需人工最终确认