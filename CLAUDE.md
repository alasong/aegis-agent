# CLAUDE.md - 全局规则

> 优先级：Root（最高）| 覆盖规则：子目录 CLAUDE.md 就近覆盖，冲突必须写"覆盖原因"

---

## 1. 工作流（Workflow）

**强制顺序**：Plan → Edit → Verify → Deliver

```
┌──────┐    ┌──────┐    ┌────────┐    ┌─────────┐
│ Plan │ → │ Edit │ → │ Verify │ → │ Deliver │
└──────┘    └──────┘    └────────┘    └─────────┘
    │           │           │              │
    ▼           ▼           ▼              ▼
 引用条款    最小改动    跑测试门禁     输出格式
```

### 1.1 Plan 阶段（必须）

- **必须引用相关 CLAUDE 条款**：在 Plan 中注明 `refs: [CLAUDE#X.X]`
- **禁止跳过 Plan 直接修改代码**
- Plan 内容必须包含：
  - 目标（What）
  - 方案（How）
  - 影响范围（Impact）
  - 回滚策略（Rollback）

### 1.2 Edit 阶段

- **最小改动原则**：只改必要的代码
- **禁止重构无关代码**
- 每次修改必须有对应的测试或验证

### 1.3 Verify 阶段（必须）

```bash
# 最低验证门禁
./tests/run_daily_tests.sh  # 必须通过
```

### 1.4 Deliver 阶段

- 输出格式见 [§4 交付格式](#4-交付格式)

---

## 2. 证据输出（Evidence）

**强制要求**：任何修改必须有可追溯的证据

### 2.1 引用清单

每次提交必须包含：

```markdown
## Evidence
- Modified: [文件路径:行号]
- Reason: [修改原因]
- Refs: [CLAUDE#条款号]
- Test: [验证方法/测试命令]
```

### 2.2 禁止行为

- ❌ 无 Plan 直接修改代码
- ❌ 修改后无测试验证
- ❌ 删除代码无回滚说明
- ❌ 引用不存在的 CLAUDE 条款

---

## 3. 安全红线（Security Red Lines）

**零容忍**：触犯以下红线立即终止

| 红线 | 说明 |
|------|------|
| `eval()` / `exec()` | 禁止动态执行用户输入 |
| SQL 拼接 | 禁止字符串拼接 SQL，必须参数化 |
| 硬编码密钥 | 禁止在代码中硬编码 API Key/密码 |
| 未授权文件访问 | 必须通过沙箱目录限制 |
| 无限制 Bash 命令 | 危险命令需要 `confirmed_by_user=True` |

### 3.1 沙箱边界

```
允许访问：sandbox/{input,process,output}/
禁止访问：系统根目录、用户主目录、.env 文件
```

---

## 4. 交付格式（Deliver Format）

### 4.1 代码修改

```markdown
## Summary
[一句话描述修改内容]

## Changes
- `path/to/file.py:123` - [修改说明]

## Test
```bash
[测试命令]
```

## Evidence
- refs: CLAUDE#X.X
```

### 4.2 功能交付

```markdown
## Feature: [功能名称]

### Acceptance
- [ ] 功能正常运行
- [ ] 测试通过
- [ ] 文档更新

### Regression
- [ ] `./tests/run_daily_tests.sh` 通过

### Non-goals
- [明确不做的事项]
```

---

## 5. 验证门禁（Gates）

### 5.1 PR 门禁

| 检查项 | 要求 |
|--------|------|
| Plan | 必须存在，引用 CLAUDE 条款 |
| Evidence | 必须存在，包含修改文件和原因 |
| Tests | `run_daily_tests.sh` 必须通过 |
| Coverage | 新代码必须有对应测试 |

### 5.2 禁止合并条件

- ❌ 缺少 Plan
- ❌ 缺少 Evidence
- ❌ 测试失败
- ❌ 安全红线违规

---

## 6. 术语定义

| 术语 | 定义 |
|------|------|
| Plan | 变更计划，包含目标、方案、影响、回滚 |
| Evidence | 可追溯的修改证据，包含文件、原因、引用 |
| Gate | 验证门禁，必须通过才能继续 |
| Red Line | 安全红线，触犯即终止 |

---

## 7. 覆盖规则

子目录 CLAUDE.md 可以覆盖本文件条款，但必须：

1. **明确标注覆盖**：`OVERRIDES: CLAUDE#X.X`
2. **写明覆盖原因**：`Reason: [为什么需要覆盖]`
3. **保持向下兼容**：不能放松安全红线

---

## 附录：快速检查清单

```markdown
## Pre-commit Checklist
- [ ] 有 Plan 且引用 CLAUDE 条款
- [ ] 修改遵循最小改动原则
- [ ] `./tests/run_daily_tests.sh` 通过
- [ ] 有 Evidence 说明
- [ ] 未触犯安全红线
```

---

## 附录：多层 CLAUDE 体系

```
优先级（就近覆盖）：root → domain → service

/CLAUDE.md                           ← 你在这里（全局规则）
/simple_agent/core/CLAUDE.md         ← 核心层（Agent 生命周期、沙箱安全）
/simple_agent/swarm/CLAUDE.md        ← 协作层（任务调度、并行执行）
/simple_agent/tools/CLAUDE.md        ← 工具层（工具开发规范）
/simple_agent/services/api/CLAUDE.md ← API 服务（认证、会话管理）
```

### 相关文档

- `docs/ARCHITECTURE_GUIDE.md` - 架构参考文档（详细架构说明）
- `CLAUDE.md` - 项目配置与开发指南

---

## 附录：代码索引（Code Index）

### 目录结构

```
simple-agent/
├── cli.py                      # CLI 入口
├── setup.py                    # 包安装配置
├── simple_agent/               # 主包
│   ├── __init__.py
│   ├── core/                   # 核心层
│   ├── swarm/                  # 协作层
│   ├── tools/                  # 工具层
│   ├── services/               # 服务层
│   ├── builtin_agents/         # 内置 Agent
│   ├── custom_agents/          # 自定义 Agent
│   ├── cli_commands/           # CLI 命令
│   ├── extensions/             # 扩展系统
│   └── integrations/           # 外部集成
├── tests/                      # 测试套件
├── configs/                    # 配置文件
├── docs/                       # 文档
├── examples/                   # 示例代码
└── webui/                      # Web UI
```

### 核心模块（core/）

| 文件 | 类/函数 | 说明 |
|------|---------|------|
| `agent.py` | `Agent` | Agent 基类，核心执行循环 |
| `agent_enhanced.py` | `EnhancedAgent` | 增强版 Agent，支持自愈 |
| `llm.py` | `LLM` | LLM 抽象层 |
| `tool.py` | `BaseTool`, `ToolResult` | 工具基类和结果类型 |
| `memory.py` | `Memory` | 消息历史管理 |
| `memory_enhanced.py` | `EnhancedMemory` | 增强记忆，支持压缩 |
| `sandbox.py` | `Sandbox` | 沙箱安全控制 |
| `tool_registry.py` | `ToolRegistry` | 工具注册中心 |
| `tool_parser.py` | `ToolParser` | 工具调用解析 |
| `factory.py` | `AgentFactory` | Agent 工厂 |
| `agent_manager.py` | `AgentManager` | Agent 生命周期管理 |
| `agent_registry.py` | `AgentRegistry` | Agent 注册中心 |
| `task_decomposer.py` | `TaskDecomposer` | 任务分解器 |
| `dependency_graph.py` | `DependencyGraph` | 依赖图管理 |
| `strategy_router.py` | `StrategyRouter` | 策略路由 |
| `session.py` | `Session` | 会话管理 |
| `resource.py` | `ResourceRepo` | 资源仓库 |
| `async_adapter.py` | `AsyncAgentAdapter` | 异步 Agent 适配器 |
| `resilience/` | - | 自愈系统 |
| `dev/` | - | 开发工具 |

### 协作模块（swarm/）

| 文件 | 类/函数 | 说明 |
|------|---------|------|
| `orchestrator.py` | `SwarmOrchestrator` | 群体智能编排器 |
| `scheduler/scheduler.py` | `TaskScheduler`, `TaskSchedulerV2` | 任务调度器 |
| `scheduler/workflow.py` | `Workflow` | 顺序工作流 |
| `scheduler/workflow_parallel.py` | `ParallelWorkflow` | 并行工作流 |
| `scheduler/workflow_types.py` | `ResultType`, `StepResult` | 工作流类型 |
| `task_scheduler.py` | `TaskGraph` | 任务依赖图 |
| `blackboard.py` | `Blackboard` | 共享黑板 |
| `message_bus.py` | `MessageBus` | 消息总线 |
| `collaboration_patterns.py` | `PairProgramming`, `Brainstorm` | 协作模式 |
| `scaling.py` | `ScalingManager` | 扩缩容管理 |
| `quality/evaluator.py` | `QualityEvaluator` | 质量评估 |

### 工具模块（tools/）

| 文件 | 类 | 说明 |
|------|-----|------|
| `bash_tool.py` | `BashTool` | Shell 命令执行 |
| `file.py` | `ReadFileTool`, `WriteFileTool` | 文件读写 |
| `web_search.py` | `WebSearchTool` | 网络搜索 |
| `web_search_tool.py` | `WebSearchTool` | 网络搜索（增强版） |
| `http_tool.py` | `HttpTool` | HTTP 请求 |
| `agent_tools.py` | `InvokeAgentTool`, `CreateWorkflowTool` | Agent 协作工具 |
| `reasoning_tools.py` | `TreeOfThoughtTool`, `SwarmVotingTool` | 推理工具 |
| `stock_market_tool.py` | `StockMarketTool` | 股票市场工具 |
| `realtime_fetcher.py` | `RealtimeFetcher` | 实时数据获取 |

### 服务模块（services/）

| 文件 | 类/函数 | 说明 |
|------|---------|------|
| `api/server.py` | `create_app()` | FastAPI 应用 |
| `api/routes.py` | - | API 路由定义 |
| `api/auth.py` | `verify_api_key()` | API Key 认证 |
| `api/models.py` | - | Pydantic 数据模型 |
| `api/usage_tracker.py` | `UsageTracker` | 用量追踪 |
| `session_store.py` | `SessionStore` | 会话持久化 |
| `websocket.py` | - | WebSocket 服务 |
| `daemon.py` | `DaemonManager` | 守护进程管理 |
| `task_scheduler.py` | `TaskSchedulerService` | 任务调度服务 |

### 内置 Agent（builtin_agents/）

| Agent | 技能 | 用途 |
|-------|------|------|
| `developer` | coding, debugging | 软件开发 |
| `architect` | planning, architecture | 架构设计 |
| `tester` | testing, verification | 测试工程 |
| `reviewer` | reviewing, security | 代码审查 |
| `deployer` | deployment, devops | 部署运维 |
| `documenter` | writing, documenting | 文档编写 |
| `ai_researcher` | research, ml | AI 研究 |
| `data_analyst` | analysis, visualization | 数据分析 |
| `security_agent` | security, audit | 安全审计 |
| `performance_agent` | optimization, profiling | 性能优化 |

### CLI 命令（cli_commands/）

| 模块 | 命令 | 说明 |
|------|------|------|
| `daemon_cmds.py` | `--start`, `--stop`, `--status` | 守护进程管理 |
| `task_cmds.py` | `task` | 任务管理 |
| `session_cmds.py` | `session` | 会话管理 |
| `workflow_cmds.py` | `workflow` | 工作流管理 |
| `agent_cmds.py` | `agent` | Agent 管理 |
| `debug_cmds.py` | `debug` | 调试工具 |
| `mode_cmds.py` | `mode` | 模式切换 |
| `track_cmds.py` | `track` | 追踪工具 |

### 测试套件（tests/）

| 类别 | 文件 | 测试数 | 说明 |
|------|------|--------|------|
| 核心 | `test_deep_core.py` | 14 | 核心深度集成测试 |
| 调度 | `test_dynamic_scheduler.py` | 29 | 动态调度器测试 |
| 并行 | `test_workflow_parallel.py` | 30 | 并行工作流测试 |
| Swarm | `test_swarm_integration.py` | 16 | Swarm 集成测试 |
| 自愈 | `test_self_healing.py` | 14 | 自愈系统测试 |
| 自愈增强 | `test_self_healing_enhanced.py` | 28 | 自愈增强测试 |
| 反思 | `test_reflection_learning.py` | 15 | 反思学习测试 |
| 开发工具 | `test_dev_tools.py` | 18 | 开发工具测试 |
| 工具执行 | `test_tool_execution.py` | - | 工具执行测试 |
| 沙箱 | `test_sandbox.py` | - | 沙箱安全测试 |
| 协作模式 | `test_collaboration_patterns.py` | - | 协作模式测试 |
| 九层架构 | `test_nine_layer_architecture.py` | - | 九层架构测试 |

### 运行测试

```bash
# 日常核心测试（推荐，约 30 秒）
./tests/run_daily_tests.sh

# 快速测试（5 分钟内）
./tests/run_quick_tests.sh

# 完整测试套件
./tests/run_all_tests.sh

# 单个测试文件
./venv/bin/python -m pytest tests/test_deep_core.py -v
```

### 配置文件

| 文件 | 说明 |
|------|------|
| `configs/agents/*.yaml` | Agent 配置文件 |
| `configs/cli_prompts.py` | CLI 提示词配置 |
| `configs/common_keywords.py` | 关键词配置 |

### 扩展系统（extensions/）

| 文件 | 类 | 说明 |
|------|-----|------|
| `base.py` | `Extension` | 扩展基类 |
| `loader.py` | `ExtensionLoader` | 扩展加载器 |
| `registry.py` | `ExtensionRegistry` | 扩展注册中心 |
| `manager.py` | `ExtensionManager` | 扩展管理器 |
| `decorator.py` | - | 扩展装饰器 |