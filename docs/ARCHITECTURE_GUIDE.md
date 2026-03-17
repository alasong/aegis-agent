# ARCHITECTURE_GUIDE.md - 架构参考文档

> **注意**：本文件是架构参考文档，不是 AGENTS.md。
>
> 多层 AGENTS.md 约束体系已按 root → domain → service 分层部署：
> - `/AGENTS.md` - 全局规则
> - `/simple_agent/core/AGENTS.md` - 核心层规则
> - `/simple_agent/swarm/AGENTS.md` - 协作层规则
> - `/simple_agent/tools/AGENTS.md` - 工具层规则
> - `/simple_agent/services/api/AGENTS.md` - API 服务规则

---

Simple Agent 系统的多 Agent 协作架构文档。本文档采用多层次结构，从概览到深入实现逐层展开。

---

## 目录

1. [架构概览](#架构概览)
2. [核心组件](#核心组件)
3. [内置 Agent 详解](#内置-agent-详解)
4. [工具系统](#工具系统)
5. [扩展系统](#扩展系统)
6. [协作模式](#协作模式)
7. [使用指南](#使用指南)

---

## 架构概览

### 三层架构

```
┌─────────────────────────────────────────────────────────────────┐
│                    用户界面层 (UI Layer)                         │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  CLI Agent (cli_agent.py) - 命令行交互                   │   │
│  │  CLI Coordinator (cli_coordinator.py) - CLI 协调器       │   │
│  │  Web UI (webui/) - Web 界面                              │   │
│  └─────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                  协作编排层 (Orchestration Layer)                │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  SwarmOrchestrator - 群体智能控制器                      │   │
│  │  TaskSchedulerV2 - 任务调度器                            │   │
│  │  ParallelWorkflow - 并行工作流                           │   │
│  │  Blackboard - 共享黑板                                   │   │
│  │  MessageBus - 消息总线                                   │   │
│  └─────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                   核心功能层 (Core Layer)                        │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  Agent - 基础代理类                                      │   │
│  │  ToolRegistry - 工具注册表                               │   │
│  │  Memory - 记忆管理                                       │   │
│  │  Sandbox - 沙箱执行环境                                  │   │
│  │  SelfHealing - 自愈系统                                  │   │
│  └─────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

### 核心数据流

```
用户输入
    │
    ▼
CLI Agent / SwarmOrchestrator
    │
    ├── 任务分解 (TaskDecomposer)
    │       │
    │       ▼
    │   子任务列表
    │
    ├── 任务调度 (TaskSchedulerV2)
    │       │
    │       ├── Agent 匹配 (基于技能/领域)
    │       │
    │       └── 依赖解析 (TaskGraph)
    │
    ├── 并行执行 (ParallelWorkflow)
    │       │
    │       ├── Agent 1 ── Tool 1, Tool 2
    │       ├── Agent 2 ── Tool 3
    │       └── Agent 3 ── Tool 4, Tool 5
    │
    └── 结果汇总 (SwarmResult)
            │
            ▼
        用户输出
```

---

## 核心组件

### 1. Agent 基类

**位置**: `simple_agent/core/agent.py`

Agent 是系统的核心执行单元，具有以下特性：

```python
class Agent:
    """
    核心属性:
    - llm: LLM 接口 (OpenAI, Anthropic 等)
    - tools: 工具列表
    - memory: 记忆管理器
    - tool_registry: 工具注册表
    - max_iterations: 最大迭代次数

    核心方法:
    - run(user_input): 执行任务主循环
    - clone(): 克隆 Agent 实例
    - to_dict() / from_dict(): 序列化/反序列化
    - save() / load(): 持久化存储
    """
```

#### 执行流程

```python
def run(user_input, verbose=True, enable_sandbox=True):
    """
    1. 感知: 添加用户输入到记忆
    2. 推理: 调用 LLM 生成响应
    3. 行动: 执行工具调用
    4. 反馈: 将结果加入记忆
    5. 循环: 直到任务完成或达到最大迭代
    """
```

#### 沙箱执行

每个任务在独立沙箱目录中执行：

```
sandbox/
├── input/          # 输入文件
├── process/        # 处理过程
│   ├── temp/       # 临时文件
│   └── cache/      # 缓存
├── output/         # 输出结果
├── sandbox/        # 隔离区域
└── manifest.json   # 任务元数据
```

### 2. SwarmOrchestrator

**位置**: `simple_agent/swarm/orchestrator.py`

群体智能控制器，协调多个 Agent 完成复杂任务。

```python
# Builder 模式创建
swarm = (SwarmOrchestratorBuilder()
    .with_agents([agent1, agent2, agent3])
    .with_llm(llm)
    .with_max_concurrent(3)
    .with_verbose(True)
    .build())

# 执行复杂任务
result = await swarm.solve("开发一个 Web 应用")
```

#### 核心流程

```
solve(complex_task)
    │
    ├── 1. 任务分解 (TaskDecomposer)
    │       - 使用 LLM 分解复杂任务
    │       - 生成子任务列表
    │
    ├── 2. 构建任务图 (TaskGraph)
    │       - 解析任务依赖关系
    │       - 构建执行拓扑
    │
    ├── 3. 执行策略选择
    │       ├── 无依赖 → ParallelWorkflow 并行执行
    │       └── 有依赖 → TaskSchedulerV2 处理依赖
    │
    └── 4. 结果汇总 (SwarmResult)
```

### 3. TaskSchedulerV2

**位置**: `simple_agent/swarm/task_scheduler.py`

任务调度器，支持依赖管理和并发执行。

```python
class TaskSchedulerV2:
    """
    功能:
    - Agent 技能匹配
    - 任务优先级管理
    - 依赖图解析
    - 并发控制
    """
```

### 4. ParallelWorkflow

**位置**: `simple_agent/swarm/scheduler/workflow_parallel.py`

并行工作流执行引擎。

```python
from simple_agent.swarm.scheduler.workflow_parallel import create_parallel_workflow

workflow = create_parallel_workflow(
    max_concurrent=3,
    continue_on_error=True
)

workflow.add_task("Task A", agent_a, instance_id="project-a")
workflow.add_task("Task B", agent_b, instance_id="project-b")

results = await workflow.execute("基础输入", verbose=True)
```

### 5. 自愈系统 (SelfHealing)

**位置**: `simple_agent/core/resilience/self_healing.py`

提供智能错误恢复能力：

```python
from simple_agent.core.resilience.self_healing import get_coordinator

coordinator = get_coordinator()

# 工具执行前检查（熔断器）
if not coordinator.can_execute_tool("WebSearchTool"):
    fallback = coordinator.try_fallback(...)

# 异常处理
result = coordinator.handle_exception(agent, exception, task)
# 返回 RecoveryResult(new_agent=..., should_retry=..., strategy=...)
```

#### 恢复策略

| 策略 | 描述 | 场景 |
|------|------|------|
| `RETRY` | 重试当前操作 | 临时性错误 |
| `SWITCH_AGENT` | 切换到其他 Agent | Agent 不匹配 |
| `COMPRESS_MEMORY` | 压缩记忆 | 上下文过长 |
| `FALLBACK` | 降级策略 | 外部服务不可用 |
| `ABORT` | 终止任务 | 无法恢复 |

---

## 内置 Agent 详解

### Agent 分类总览

| 分类 | 数量 | 用途 |
|------|------|------|
| 核心开发 | 6 | 软件工程全流程 |
| 产品与设计 | 2 | 产品规划与文档 |
| AI 与机器学习 | 6 | AI/ML 研发 |
| 数据与量化 | 6 | 数据分析与金融 |
| 交易与风险 | 4 | 量化交易与风控 |
| 专家系统 | 2 | 安全与性能优化 |
| CLI 专用 | 1 | 命令行交互 |

### 核心开发 Agent

#### 开发工程师 (developer)

```yaml
文件: builtin_agents/configs/developer.yaml
工具: ReadFileTool, WriteFileTool, BashTool
领域: software_engineering, programming
迭代: 15

能力:
- 代码编写: 清晰、高效、可维护
- 功能实现: 准确理解需求，完整实现
- 技术选型: 根据场景选择方案
- 代码优化: 性能优化、重构
```

#### 架构师 (architect)

```yaml
文件: builtin_agents/configs/architect.yaml
工具: ReadFileTool, WriteFileTool, WebSearchTool
领域: software_engineering, system_design

能力:
- 系统架构设计
- 技术方案评审
- 架构模式推荐
- 技术债务治理
```

#### 测试工程师 (tester)

```yaml
文件: builtin_agents/configs/tester.yaml
工具: ReadFileTool, WriteFileTool, BashTool
领域: software_engineering, quality_assurance

能力:
- 测试用例设计
- 自动化测试脚本
- 质量保证流程
- Bug 分析与定位
```

#### 部署工程师 (deployer)

```yaml
文件: builtin_agents/configs/deployer.yaml
工具: ReadFileTool, WriteFileTool, BashTool
领域: software_engineering, devops

能力:
- CI/CD 流程配置
- 容器化部署
- 环境配置管理
- 发布流程自动化
```

#### 代码审查员 (reviewer)

```yaml
文件: builtin_agents/configs/reviewer.yaml
工具: ReadFileTool, WriteFileTool
领域: software_engineering, code_review

能力:
- 代码质量审查
- 安全漏洞检测
- 性能问题识别
- 最佳实践建议
```

#### 软件开发工程师 (software_developer)

```yaml
文件: builtin_agents/configs/software_developer.yaml
工具: ReadFileTool, WriteFileTool, BashTool
领域: full_stack_development

能力:
- 全栈开发
- 前后端协作
- 数据库设计
- API 开发
```

### 任务规划师 (planner)

**特殊角色**：负责复杂任务的分解和编排。

```yaml
文件: builtin_agents/configs/planner.yaml
工具: InvokeAgentTool, CreateWorkflowTool, ListAgentsTool,
      WebSearchTool, BashTool, ReadFileTool, WriteFileTool

核心能力:
- 任务分解与规划
- Agent 调度与协作
- 工作流编排
- 迭代优化

推理工具选择:
| 任务类型 | 使用工具 |
|----------|---------|
| 方案设计/规划 | MultiPathOptimizerTool |
| 代码/文档优化 | IterativeOptimizerTool |
| 重大决策 | SwarmVotingTool |
| 复杂探索 | TreeOfThoughtTool |
```

### AI 与机器学习 Agent

| Agent | 配置文件 | 专业领域 |
|-------|---------|---------|
| AI 研究员 | `ai_researcher.yaml` | AI 算法研究、论文分析 |
| ML 工程师 | `ml_engineer.yaml` | 机器学习模型开发 |
| MLOps 工程师 | `mlops_engineer.yaml` | ML 系统运维 |
| CV 工程师 | `cv_engineer.yaml` | 计算机视觉 |
| NLP 工程师 | `nlp_engineer.yaml` | 自然语言处理 |
| 提示词工程师 | `prompt_engineer.yaml` | Prompt 设计优化 |

### 数据与金融 Agent

| Agent | 配置文件 | 专业领域 |
|-------|---------|---------|
| 数据分析师 | `data_analyst.yaml` | 数据分析、可视化 |
| 数据工程师 | `data_engineer.yaml` | 数据管道、ETL |
| 量化分析师 | `quant_analyst.yaml` | 量化策略开发 |
| 金融分析师 | `financial_analyst.yaml` | 财务分析、估值 |
| 信用分析师 | `credit_analyst.yaml` | 信用风险评估 |
| 投资顾问 | `investment_advisor.yaml` | 投资组合建议 |

### 专家系统 Agent

| Agent | 配置文件 | 专业领域 |
|-------|---------|---------|
| 安全专家 | `security_agent.yaml` | 安全审计、漏洞修复 |
| 性能优化专家 | `performance_agent.yaml` | 性能调优、瓶颈分析 |

---

## 工具系统

### 工具架构

```
simple_agent/tools/
├── __init__.py          # 核心工具导出
├── file.py              # 文件工具 (ReadFileTool, WriteFileTool)
├── bash_tool.py         # Shell 命令工具
├── web_search.py        # 网络搜索工具
├── http_tool.py         # HTTP 请求工具
├── agent_tools.py       # Agent 调用工具
├── reasoning_tools.py   # 推理增强工具
└── stock_data.py        # 金融数据工具
```

### 核心工具

#### BashTool

优先使用的核心工具，遵循最小化原则：

```python
# 环境操作
BashTool.execute("pip install numpy")
BashTool.execute("npm install express")

# 文件处理
BashTool.execute("cat file.txt | grep pattern")
BashTool.execute("find . -name '*.py' -exec rm {} \\;")

# 程序运行
BashTool.execute("python script.py")
BashTool.execute("node app.js")

# 系统工具
BashTool.execute("curl -s https://api.example.com/data | jq '.result'")
```

#### ReadFileTool / WriteFileTool

```python
# 读取文件
content = ReadFileTool.execute(path="/path/to/file")

# 写入文件
WriteFileTool.execute(path="/path/to/file", content="file content")
```

### Agent 协作工具

#### InvokeAgentTool

调用单个专业 Agent：

```python
InvokeAgentTool.execute(
    agent_type="developer",
    task="实现用户认证功能",
    output_dir="/output"
)
```

#### CreateWorkflowTool

创建多步骤工作流：

```python
CreateWorkflowTool.execute(
    workflow=[
        {"agent": "architect", "task": "设计系统架构"},
        {"agent": "developer", "task": "实现核心功能"},
        {"agent": "tester", "task": "编写测试用例"}
    ],
    parallel=True,
    output_dir="/output"
)
```

#### ListAgentsTool

查询可用 Agent：

```python
agents = ListAgentsTool.execute()
# 返回: [{"type": "developer", "description": "..."}, ...]
```

### 推理增强工具

| 工具 | 用途 | 参数 |
|------|------|------|
| `TreeOfThoughtTool` | 思维树探索 | breadth=3, depth=3 |
| `IterativeOptimizerTool` | 迭代优化 | max_rounds=3, threshold=0.75 |
| `SwarmVotingTool` | 群体投票决策 | rounds=2 |
| `MultiPathOptimizerTool` | 多路径优化 | paths=3, keep_top=2 |

### 工具注册表

```python
from simple_agent.core.resource import repo

# 获取工具实例
tool = repo.get_tool_instance("WebSearchTool")

# 注册自定义工具
repo.register_tool(MyCustomTool())
```

---

## 扩展系统

### 架构设计

```
simple_agent/extensions/
├── base.py          # Extension 基类
├── loader.py        # 扩展加载器
├── registry.py      # 扩展注册表
├── manager.py       # 生命周期管理
├── dynamic.py       # 动态能力注册
└── decorator.py     # 装饰器简化创建
```

### 创建扩展

#### 方式一：继承基类

```python
from simple_agent.extensions import Extension, ExtensionConfig

class MyExtension(Extension):
    def initialize(self):
        # 初始化逻辑
        pass

    def register_tools(self):
        # 注册工具
        return [MyTool()]

    def shutdown(self):
        # 清理资源
        pass
```

#### 方式二：使用装饰器

```python
from simple_agent.extensions import tool_extension

@tool_extension("my_tool")
def my_custom_tool(query: str) -> dict:
    """工具描述"""
    return {"result": process(query)}
```

### 动态能力

```python
from simple_agent.extensions import (
    get_tool_registry,
    get_strategy_registry,
    get_agent_manager
)

# 动态注册工具
tool_registry = get_tool_registry()
tool_registry.register("my_tool", MyTool)

# 动态注册策略
strategy_registry = get_strategy_registry()
strategy_registry.register("my_strategy", my_strategy_func)

# 热插拔 Agent
agent_manager = get_agent_manager()
agent_manager.register("my_agent", MyAgent)
```

### 场景扩展

系统预置了常见场景的扩展包：

```
customization/scene/
├── web_dev/          # Web 开发场景
│   ├── frontend/     # 前端工具
│   └── backend/      # 后端工具
├── data_analysis/    # 数据分析场景
│   ├── analysis/     # 分析工具
│   └── visualization/ # 可视化工具
└── ai_dev/           # AI 开发场景
    ├── ml/           # 机器学习
    └── llm/          # 大语言模型
```

```python
from simple_agent.extensions import load_scene

# 加载场景扩展
load_scene("web_dev")
load_scene("data_analysis")
```

---

## 协作模式

### 协作模式类型

**位置**: `simple_agent/swarm/collaboration_patterns.py`

| 模式 | 描述 | 适用场景 |
|------|------|---------|
| 结对编程 | 两个 Agent 协作开发 | 代码实现、代码审查 |
| 头脑风暴 | 多 Agent 发散思维 | 方案设计、创意生成 |
| 评审投票 | 多 Agent 投票决策 | 方案选择、质量评估 |
| 层级审批 | Agent 层级确认 | 重要决策、发布审批 |

### 使用示例

```python
from simple_agent.swarm.collaboration_patterns import (
    PairProgramming,
    Brainstorm,
    ReviewVoting
)

# 结对编程
pair = PairProgramming(developer, reviewer)
result = pair.execute("实现用户认证模块")

# 头脑风暴
brainstorm = Brainstorm([architect, developer, tester])
ideas = brainstorm.execute("设计高可用系统架构")

# 评审投票
voting = ReviewVoting([reviewer1, reviewer2, reviewer3])
decision = voting.execute("选择数据库方案：PostgreSQL vs MySQL")
```

### 共享黑板

```python
from simple_agent.swarm.blackboard import Blackboard

# 创建共享黑板
blackboard = Blackboard()

# Agent 写入数据
blackboard.write("architecture", {"type": "microservices"})

# 其他 Agent 读取数据
arch = blackboard.read("architecture")

# 订阅变化
blackboard.subscribe("architecture", on_architecture_change)
```

### 消息总线

```python
from simple_agent.swarm.message_bus import MessageBus

bus = MessageBus()

# 发布消息
bus.publish("task.completed", {"task_id": "t1", "result": "..."})

# 订阅消息
bus.subscribe("task.*", on_task_event)
```

---

## 使用指南

### 基本使用

```python
from simple_agent.builtin_agents import create_builtin_agent
from simple_agent.core.llm import OpenAILLM

# 创建 Agent
llm = OpenAILLM()
developer = create_builtin_agent("developer", llm)

# 执行任务
result = developer.run("实现一个快速排序算法")
```

### Swarm 协作

```python
from simple_agent.swarm.orchestrator import SwarmOrchestratorBuilder
from simple_agent.builtin_agents import create_builtin_agent

# 创建 Agent 池
agents = [
    create_builtin_agent("planner"),
    create_builtin_agent("architect"),
    create_builtin_agent("developer"),
    create_builtin_agent("tester")
]

# 构建 Swarm
swarm = (SwarmOrchestratorBuilder()
    .with_agents(agents)
    .with_max_concurrent(3)
    .build())

# 执行复杂任务
result = await swarm.solve("开发一个 RESTful API 服务")
```

### 并行工作流

```python
from simple_agent.swarm.scheduler.workflow_parallel import create_parallel_workflow

workflow = create_parallel_workflow(max_concurrent=3)

# 添加并行任务
workflow.add_task("设计架构", architect_agent)
workflow.add_task("编写文档", documenter_agent)
workflow.add_task("配置 CI/CD", deployer_agent)

# 执行
results = await workflow.execute("项目初始化")
```

### 自定义 Agent

#### 方式一：配置文件

```yaml
# configs/agents/my_agent.yaml
name: 我的 Agent
version: 1.0.0
description: 自定义 Agent 描述
system_prompt: |
  你是专业的 XXX...
tools:
  - ReadFileTool
  - WriteFileTool
  - BashTool
max_iterations: 15
domains:
  - custom_domain
```

#### 方式二：代码创建

```python
from simple_agent.core.agent import Agent
from simple_agent.tools import BashTool, ReadFileTool

agent = Agent(
    llm=OpenAILLM(),
    tools=[BashTool(), ReadFileTool()],
    system_prompt="你是专业的...",
    name="CustomAgent",
    max_iterations=10
)
```

### CLI 使用

```bash
# 交互模式
./venv/bin/python cli.py

# 单次任务
./venv/bin/python cli.py "分析项目结构并生成文档"

# API 服务模式
./venv/bin/python cli.py --start
./venv/bin/python cli.py --status
./venv/bin/python cli.py --stop
```

---

## 附录

### 文件结构

```
simple_agent/
├── __init__.py
├── cli.py                  # CLI 入口
├── cli_agent.py            # CLI Agent 实现
├── cli_coordinator.py      # CLI 协调器
├── core/                   # 核心功能
│   ├── agent.py            # Agent 基类
│   ├── llm.py              # LLM 接口
│   ├── memory.py           # 记忆管理
│   ├── sandbox.py          # 沙箱环境
│   ├── tool_registry.py    # 工具注册表
│   └── resilience/         # 自愈系统
│       ├── self_healing.py
│       └── reflection.py
├── builtin_agents/         # 内置 Agent
│   ├── __init__.py
│   └── configs/            # YAML 配置
├── swarm/                  # 群体智能
│   ├── orchestrator.py     # 控制器
│   ├── scheduler/          # 调度器
│   ├── blackboard.py       # 共享黑板
│   ├── message_bus.py      # 消息总线
│   └── collaboration_patterns.py
├── tools/                  # 工具集
├── extensions/             # 扩展系统
└── integrations/           # 外部集成
```

### 相关文档

- `docs/ARCHITECTURE.md` - 架构详细文档
- `docs/BUILTIN_AGENTS.md` - 内置 Agent 列表
- `docs/SWARM.md` - Swarm 使用指南
- `docs/SERVICE.md` - 本地服务化文档
- `docs/SELF_HEALING_ARCH.md` - 自愈系统架构
- `docs/REFLECTION_LEARNING.md` - 反思学习文档

### 测试

```bash
# 日常核心测试
./tests/run_daily_tests.sh

# 快速测试
./tests/run_quick_tests.sh

# 完整测试
./tests/run_all_tests.sh
```