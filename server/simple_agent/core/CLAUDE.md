# CLAUDE.md - 核心层（Core Domain）

> **优先级**：Domain（覆盖 Root）
> **适用范围**：`simple_agent/core/` 目录下所有代码

---

## 核心职责（Core Responsibilities）

核心层仅包含以下组件（约 30 文件，6865 行）：

| 模块 | 文件 | 行数 | 职责 |
|------|------|------|------|
| **Agent 核心** | `agent.py`, `agent_enhanced.py`, `layered_agent.py`, `nine_layer_enhanced_agent.py` | ~2000 | Agent 生命周期、执行循环 |
| **工具系统** | `tool.py`, `tool_registry.py`, `tool_parser.py` | ~760 | 工具基类、注册、解析 |
| **记忆管理** | `memory.py`, `memory_enhanced.py` | ~500 | 消息历史、压缩 |
| **LLM 抽象** | `llm.py` | ~300 | LLM 接口层 |
| **工厂模式** | `factory.py`, `resource.py` | ~400 | Agent 创建、资源仓库 |
| **策略路由** | `strategies.py`, `cached_strategy_router.py`, `reasoning_modes.py` | ~600 | 执行策略选择 |
| **自愈系统** | `resilience/` 目录 | ~1500 | 异常恢复、断路器、降级 |
| **其他** | `sandbox.py`, `agent_registry.py`, `async_adapter.py`, `execution_context.py`, `config_loader.py`, `dependency_graph.py`, `processing_path_selector.py`, `task_types.py` | ~800 | 沙箱、注册表、配置等 |

---

## 已迁移模块（Migrated Modules）

以下模块已从 core 迁移至对应目录：

| 原路径 | 新路径 | 原因 |
|--------|--------|------|
| `core/script_security.py` | `security/script_security.py` | 安全审计职责 |
| `core/fact_checker.py` | `security/fact_checker.py` | 安全验证职责 |
| `core/debug.py` | `dev/debug.py` | 开发工具职责 |
| `core/flow_tracer.py` | `dev/flow_tracer.py` | 开发工具职责 |
| `core/session.py` | `services/session.py` | 会话服务职责 |
| `core/session_output.py` | `services/session_output.py` | 输出服务职责 |
| `core/task_decomposer.py` | `swarm/task_decomposer.py` | 任务分解职责 |
| `core/task_queue.py` | `swarm/task_queue.py` | 任务队列职责 |
| `core/task_coordinator.py` | `swarm/task_coordinator.py` | 任务协调职责 |
| `core/rich_output.py` | `tools/rich_output.py` | 工具输出职责 |

---

## 1. Agent 生命周期（Agent Lifecycle）

### 1.1 Agent 创建规范

```python
# 必须通过工厂方法或配置创建
from simple_agent.core.factory import create_agent
agent = create_agent("developer", llm)

# 或使用资源仓库
from simple_agent.core import repo
agent = repo.create_agent("developer")
```

### 1.2 Agent 执行入口

```python
# 唯一入口：Agent.run()
result = agent.run(
    user_input="任务描述",
    verbose=True,
    enable_sandbox=True,      # 启用沙箱
    enable_self_healing=True  # 启用自愈
)
```

### 1.3 状态转换

```
CREATED → RUNNING → [COMPLETED | FAILED | TIMEOUT]
                ↑           |
                └── RECOVER ┘ (自愈)
```

---

## 2. 沙箱安全（Sandbox Security）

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

# 禁止
✗ ReadFileTool(path="/etc/passwd")
✗ WriteFileTool(path="/root/.ssh/authorized_keys")
```

---

## 3. 工具执行（Tool Execution）

### 3.1 工具注册

```python
from simple_agent.core.tool_registry import ToolRegistry

registry = ToolRegistry()
registry.register(MyTool())  # 必须是 BaseTool 子类
```

### 3.2 错误处理

```python
# 工具必须返回 ToolResult
return ToolResult(
    success=True/False,
    output="执行结果",
    error="错误信息（仅失败时）"
)
```

---

## 4. 自愈系统（Self-Healing）

### 4.1 恢复策略

| 策略 | 触发条件 | 行为 |
|------|---------|------|
| RETRY | 临时错误 | 重试当前操作 |
| SWITCH_AGENT | Agent 不匹配 | 切换其他 Agent |
| COMPRESS_MEMORY | 上下文过长 | 压缩记忆 |
| FALLBACK | 外部服务不可用 | 使用降级方案 |
| ABORT | 无法恢复 | 终止任务 |

### 4.2 最大恢复次数

```python
MAX_RECOVERY_ATTEMPTS = 3
```

---

## 5. 验证门禁（Gates）

### 5.1 核心层测试

```bash
# 必须通过
python3 -m pytest tests/test_deep_core.py -v
python3 -m pytest tests/test_self_healing.py -v
```

### 5.2 Agent 行为验证

```python
def test_agent_lifecycle():
    agent = create_agent("developer")
    assert agent.llm is not None
    assert len(agent.tool_registry.get_all_tools()) > 0
```

---

## 6. Non-goals

本层不负责：
- **安全审计** → 见 `security/CLAUDE.md`
- **开发工具** → 见 `dev/CLAUDE.md`
- **会话服务** → 见 `services/CLAUDE.md`
- **任务调度** → 见 `swarm/CLAUDE.md`
- **工具输出** → 见 `tools/CLAUDE.md`
- **API 服务** → 见 `services/api/CLAUDE.md`
- **Agent 池管理** → 见 `swarm/CLAUDE.md`
- **工具具体实现** → 见 `tools/CLAUDE.md`

---

## 7. 模块导出（Exports）

`core/__init__.py` 导出：

```python
# 核心组件
Agent, AgentInfo, Memory, LLM, ToolRegistry, BaseTool, ToolResult

# 工厂和资源
create_agent, get_agent, list_agents, repo, ResourceRepository

# 策略
ExecutionStrategy, DirectStrategy, PlanReflectStrategy, StrategyFactory

# 自愈系统（来自 resilience/）
SelfHealingCoordinator, CircuitBreaker, MemoryCompactor, ...

# 异步适配
AsyncAgentAdapter
```

---

## 8. 回归测试集（Regression）

修改 `core/` 目录必须跑：

```bash
python3 -m pytest tests/test_deep_core.py tests/test_self_healing.py tests/test_dynamic_scheduler.py -v
```

---

## 9. Import 规范

从其他模块导入核心组件：

```python
# 正确
from simple_agent.core.agent import Agent
from simple_agent.core.memory import Memory
from simple_agent.core.resilience.self_healing import SelfHealingCoordinator

# 错误（已废弃）
from core.agent import Agent  # ❌
from simple_agent.core.debug import tracker  # ❌ 已迁移至 dev
```

导入已迁移模块：

```python
# 安全模块
from simple_agent.security.script_security import SecurityAuditor
from simple_agent.security.fact_checker import FactChecker

# 开发工具
from simple_agent.dev.debug import DebugTracker
from simple_agent.dev.flow_tracer import FlowTracer

# 服务模块
from simple_agent.services.session_output import SessionOutputManager

# 协作模块
from simple_agent.swarm.task_decomposer import TaskDecomposer
from simple_agent.swarm.task_queue import TaskQueue

# 工具模块
from simple_agent.tools.rich_output import RichOutput
```