# AGENTS.md - 核心层（Core Domain）

> **优先级**：Domain（覆盖 Root）
> **适用范围**：`simple_agent/core/` 目录下所有代码

---

## 1. Agent 生命周期（Agent Lifecycle）

**OVERRIDES**: 无（补充 Root#1）

### 1.1 Agent 创建规范

```python
# 必须通过工厂方法或配置创建
from simple_agent.builtin_agents import create_builtin_agent
agent = create_builtin_agent("developer", llm)

# 禁止直接实例化（除非自定义 Agent）
# ❌ agent = Agent(llm=llm, tools=[...])
```

### 1.2 Agent 执行入口

```python
# 唯一入口：Agent.run()
result = agent.run(
    user_input="任务描述",
    verbose=True,
    enable_sandbox=True,      # 必须启用沙箱
    enable_self_healing=True  # 必须启用自愈
)
```

### 1.3 状态转换

```
CREATED → RUNNING → [COMPLETED | FAILED | TIMEOUT]
                ↑           |
                └── RECOVER ┘ (自愈)
```

### 1.4 Invariants（不变量）

| ID | 不变量 | 验证方法 |
|----|--------|---------|
| I1 | Agent 必须有 LLM | `assert agent.llm is not None` |
| I2 | 迭代次数必须有限 | `assert 1 <= iteration <= max_iterations` |
| I3 | 工具调用必须记录 | `len(memory.tool_results) >= 0` |
| I4 | 异常必须捕获 | try-except 包裹所有工具调用 |

---

## 2. 沙箱安全（Sandbox Security）

**OVERRIDES**: 无（细化 Root#3）

### 2.1 目录结构

```
sandbox/{task_id}/
├── input/          # 只读
├── process/        # 读写
│   ├── temp/       # 临时文件（自动清理）
│   └── cache/      # 缓存
├── output/         # 写入结果
└── manifest.json   # 任务元数据
```

### 2.2 访问控制

```python
# 允许
✓ ReadFileTool(path="sandbox/.../input/file.txt")
✓ WriteFileTool(path="sandbox/.../output/result.txt")
✓ BashTool(cmd="ls sandbox/.../process/")

# 禁止
✗ ReadFileTool(path="/etc/passwd")
✗ WriteFileTool(path="/root/.ssh/authorized_keys")
✗ BashTool(cmd="rm -rf /")
```

### 2.3 危险命令白名单

必须 `confirmed_by_user=True`：

```python
DANGEROUS_COMMANDS = [
    "rm -rf",
    "sudo",
    "chmod 777",
    "> /dev/",
    "mkfs",
    "dd if=",
]
```

---

## 3. 工具执行（Tool Execution）

### 3.1 工具注册

```python
# 必须通过 ToolRegistry 注册
from simple_agent.core.tool_registry import ToolRegistry

registry = ToolRegistry()
registry.register(MyTool())  # 必须是 BaseTool 子类
```

### 3.2 工具执行流程

```
LLM 生成 tool_calls
    ↓
ToolRegistry.get(tool_name)
    ↓
BaseTool.execute(**arguments)
    ↓
ToolResult(success, output, error)
    ↓
Memory.add_tool_result()
```

### 3.3 错误处理规范

```python
# 工具必须返回 ToolResult
return ToolResult(
    success=True/False,
    output="执行结果",
    error="错误信息（仅失败时）"
)

# 禁止直接抛出异常到 Agent 层
# ❌ raise Exception("工具失败")
```

---

## 4. 记忆管理（Memory Management）

### 4.1 消息类型

| 类型 | 方法 | 用途 |
|------|------|------|
| System | `add_system()` | 系统提示词 |
| User | `add_user()` | 用户输入 |
| Assistant | `add_assistant()` | Agent 响应 |
| Tool | `add_tool_result()` | 工具执行结果 |

### 4.2 记忆压缩

当 `len(messages) > threshold` 时触发压缩：

```python
from simple_agent.core.resilience.self_healing import get_coordinator
coordinator.try_compact_memory(messages, task_id)
```

---

## 5. 自愈系统（Self-Healing）

**OVERRIDES**: 无（补充 Root#1）

### 5.1 恢复策略

| 策略 | 触发条件 | 行为 |
|------|---------|------|
| RETRY | 临时错误 | 重试当前操作 |
| SWITCH_AGENT | Agent 不匹配 | 切换其他 Agent |
| COMPRESS_MEMORY | 上下文过长 | 压缩记忆 |
| FALLBACK | 外部服务不可用 | 使用降级方案 |
| ABORT | 无法恢复 | 终止任务 |

### 5.2 最大恢复次数

```python
MAX_RECOVERY_ATTEMPTS = 3
```

---

## 6. 验证门禁（Gates）

**OVERRIDES**: Root#5（更严格）

### 6.1 核心层测试

```bash
# 必须通过
./venv/bin/python -m pytest tests/test_deep_core.py -v
./venv/bin/python -m pytest tests/test_self_healing.py -v
```

### 6.2 Agent 行为验证

```python
# 每个 Agent 修改必须验证
def test_agent_lifecycle():
    agent = create_builtin_agent("developer")
    assert agent.llm is not None
    assert len(agent.tool_registry.get_all_tools()) > 0
    result = agent.run("测试任务", max_iterations=1)
    assert result is not None
```

---

## 7. 回归测试集（Regression）

修改 `core/` 目录必须跑：

```bash
# 完整回归
./venv/bin/python -m pytest tests/test_deep_core.py tests/test_self_healing.py tests/test_sandbox.py -v
```

---

## 8. Non-goals

本层不负责：
- Agent 池管理 → 见 `swarm/AGENTS.md`
- 工具具体实现 → 见 `tools/AGENTS.md`
- API 服务 → 见 `services/api/AGENTS.md`