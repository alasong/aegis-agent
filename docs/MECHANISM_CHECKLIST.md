# Simple Agent 机制清单

> 最后更新：2026-03-27

---

## 一、文档体系

### 1.1 CLAUDE.md 分层约束

| 层级 | 文件 | 优先级 | 覆盖规则 |
|------|------|--------|----------|
| Root | `/CLAUDE.md` | 最高 | 全局规则 |
| Domain | `/simple_agent/core/CLAUDE.md` | 中 | 覆盖 Root，需声明 OVERRIDES |
| Domain | `/simple_agent/swarm/CLAUDE.md` | 中 | 覆盖 Root，需声明 OVERRIDES |
| Domain | `/simple_agent/tools/CLAUDE.md` | 中 | 覆盖 Root，需声明 OVERRIDES |
| Service | `/simple_agent/services/api/CLAUDE.md` | 低 | 覆盖 Domain，需声明 OVERRIDES |

### 1.2 文档引用关系

```
CLAUDE.md (Root)
├── 约束 → simple_agent/core/CLAUDE.md
├── 约束 → simple_agent/swarm/CLAUDE.md
├── 约束 → simple_agent/tools/CLAUDE.md
└── 约束 → simple_agent/services/api/CLAUDE.md

docs/
├── ARCHITECTURE_GUIDE.md    # 架构参考（非约束）
├── FEATURES.md              # 功能清单
├── BUILTIN_AGENTS.md        # 内置 Agent 列表
├── NINE_LAYER_ARCHITECTURE.md # 九层架构说明
└── ...
```

---

## 二、核心机制

### 2.1 Agent 生命周期

```
创建 → 运行 → [成功|失败|超时]
           ↑      |
           └── 自愈恢复
```

**关键文件**：
- `simple_agent/core/agent.py` - Agent 基类
- `simple_agent/core/agent_enhanced.py` - 增强版 Agent
- `simple_agent/core/factory.py` - Agent 工厂
- `simple_agent/core/agent_manager.py` - Agent 管理器

### 2.2 任务调度

```
TaskSchedulerV2 → DynamicScheduler
    ├── 任务分解：TaskDecomposer
    ├── 依赖管理：TaskGraph
    ├── Agent 匹配：技能/领域
    └── 并行执行：ParallelWorkflow
```

**关键文件**：
- `simple_agent/swarm/task_scheduler.py` - 任务调度器
- `simple_agent/swarm/scheduler/scheduler.py` - 动态调度器
- `simple_agent/swarm/scheduler/workflow_parallel.py` - 并行工作流

### 2.3 工具系统

```
BaseTool (抽象基类)
├── BashTool      - Shell 命令
├── ReadFileTool  - 文件读取
├── WriteFileTool - 文件写入
├── WebSearchTool - 网络搜索
├── InvokeAgentTool - Agent 调用
└── ...
```

**关键文件**：
- `simple_agent/core/tool.py` - 工具基类
- `simple_agent/core/tool_registry.py` - 工具注册中心
- `simple_agent/tools/*.py` - 具体工具实现

### 2.4 自愈系统

| 组件 | 功能 | 开销 |
|------|------|------|
| CircuitBreaker | 熔断器，避免重复失败 | 0s |
| FallbackProvider | 降级策略 | <0.1s |
| MemoryCompactor | 记忆压缩 | ~0.5s |
| AgentPool | Agent 预加载池 | <0.1s |
| IncrementalCheckpointManager | 增量检查点 | ~0.05s |
| GracefulDegradation | 优雅降级 | 自动 |

**关键文件**：
- `simple_agent/core/resilience/self_healing.py` - 自愈协调器
- `simple_agent/core/resilience/circuit_breaker.py` - 熔断器
- `simple_agent/core/resilience/fallback.py` - 降级提供者

---

## 三、配置系统

### 3.1 统一配置模块

**文件**：`simple_agent/config.py`

| 配置类 | 用途 |
|--------|------|
| TimeoutConfig | 超时配置（HTTP、工具、Agent） |
| APIConfig | API 端点配置 |
| RetryConfig | 重试策略配置 |
| ConcurrencyConfig | 并发控制配置 |
| AgentConfig | Agent 默认配置 |
| SandboxConfig | 沙箱安全配置 |

### 3.2 统一任务类型

**文件**：`simple_agent/core/task_types.py`

| 类型 | 用途 |
|------|------|
| Task | 统一任务定义 |
| TaskStatus | 任务状态枚举 |
| TaskPriority | 任务优先级枚举 |
| TaskNode | 任务节点（依赖图） |

### 3.3 业务流程跟踪

**文件**：`simple_agent/core/flow_tracer.py`

```python
from simple_agent.core import flow_tracer, enable_flow_trace

enable_flow_trace(verbose=True)
flow_tracer.start_flow("业务流程名称")
flow_tracer.step("步骤名称")
flow_tracer.tool_call("BashTool", command="ls")
flow_tracer.end_flow(success=True)
flow_tracer.print_flow()
```

---

## 四、九层架构

| 层级 | 名称 | 文件/内容 |
|------|------|----------|
| L1 | Identity | IDENTITY.md - 身份定义 |
| L2 | Workspace Files | AGENTS.md/CLAUDE.md, MEMORY.md |
| L3 | Global Context | 全局上下文 |
| L4 | Task Context | 任务上下文 |
| L5 | Session History | 会话历史 |
| L6 | Reasoning Mode | 推理模式 |
| L7 | Execution State | 执行状态 |
| L8 | Reflection | 反思层 |
| L9 | Meta-Learning | 元学习 |

**关键文件**：
- `simple_agent/core/nine_layer/` - 九层实现
- `configs/nine_layer_examples/` - 示例配置

---

## 五、内置 Agent

### 5.1 开发类

| Agent | 技能 |
|-------|------|
| developer | coding, debugging |
| architect | planning, architecture |
| tester | testing, verification |
| reviewer | reviewing, security |
| deployer | deployment, devops |

### 5.2 数据类

| Agent | 技能 |
|-------|------|
| data_analyst | analysis, visualization |
| data_engineer | data_engineering, big_data |
| ai_researcher | research, ml |

### 5.3 金融类

| Agent | 技能 |
|-------|------|
| quant_analyst | quantitative_finance |
| financial_analyst | finance, investment |
| trading_strategist | algorithmic_trading |

**配置目录**：`configs/agents/*.yaml`

---

## 六、测试体系

### 6.1 测试脚本

| 脚本 | 用途 | 时间 |
|------|------|------|
| `run_daily_tests.sh` | 日常核心测试 | ~30s |
| `run_quick_tests.sh` | 快速测试 | <5min |
| `run_all_tests.sh` | 完整测试套件 | ~10min |

### 6.2 关键测试文件

| 文件 | 测试数 | 覆盖范围 |
|------|--------|----------|
| `test_deep_core.py` | 14 | 核心集成 |
| `test_self_healing.py` | 28 | 自愈系统 |
| `test_workflow_parallel.py` | 30 | 并行工作流 |
| `test_dynamic_scheduler.py` | 29 | 动态调度 |
| `test_config.py` | 40 | 配置模块 |
| `test_task_types.py` | - | 任务类型 |
| `test_flow_tracer.py` | 14 | 流程跟踪 |

---

## 七、已知问题与改进

### 7.1 已解决

- [x] 空 except 块 → 使用具体异常类型
- [x] 硬编码超时值 → TimeoutConfig
- [x] 分散的 Task 定义 → task_types.py
- [x] AGENTS.md 重命名为 CLAUDE.md

### 7.2 待解决

- [ ] 5 个 get_agent() 函数重复 → 统一入口
- [ ] Memory 双系统 → MemoryInterface
- [ ] 策略模式双重实现 → 废弃 strategies.py 工厂
- [ ] 全局单例过多 → 依赖注入

---

## 八、快速参考

### 8.1 常用命令

```bash
# 运行测试
./tests/run_daily_tests.sh

# 创建 Agent
from simple_agent.builtin_agents import create_builtin_agent
agent = create_builtin_agent("developer", llm)

# 运行 Agent
result = agent.run("任务描述", verbose=True)

# 启用调试
from simple_agent.core import enable_debug, enable_flow_trace
enable_debug(verbose=True)
enable_flow_trace(verbose=True)
```

### 8.2 目录结构

```
simple-agent/
├── CLAUDE.md                    # 全局规则
├── simple_agent/
│   ├── config.py                # 统一配置
│   ├── core/
│   │   ├── CLAUDE.md           # 核心层规则
│   │   ├── agent.py            # Agent 基类
│   │   ├── task_types.py       # 任务类型
│   │   └── flow_tracer.py      # 流程跟踪
│   ├── swarm/
│   │   ├── CLAUDE.md           # 协作层规则
│   │   └── scheduler/          # 调度器
│   ├── tools/
│   │   └── CLAUDE.md           # 工具层规则
│   └── services/api/
│       └── CLAUDE.md           # API 规则
├── tests/                       # 测试套件
└── configs/                     # 配置文件
```