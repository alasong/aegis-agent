# Simple Agent 架构设计

## 1. 架构概览

Simple Agent 是一个多层架构的智能代理系统，支持复杂的多代理协作和智能任务执行。

### 1.1 核心价值

- **群体智能**: 通过多 Agent 协同完成复杂任务
- **智能任务管理**: 自动任务分解、智能调度和依赖管理
- **专业化协作**: 多种协作模式适应不同场景
- **模块化设计**: 组件职责分明，便于维护和扩展
- **CLI/Server 分离**: 支持远程部署，轻量客户端

### 1.2 整体架构

```
┌─────────────────────────────────────────────────────────┐
│                    CLI 客户端                            │
│  ┌─────────────────────────────────────────────────┐   │
│  │  ApiClient  •  会话命令  •  流式输出            │   │
│  └─────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────┘
                              │ HTTP/SSE
                              ▼
┌─────────────────────────────────────────────────────────┐
│                    Server 服务端                         │
│  ┌─────────────────────────────────────────────────┐   │
│  │              TaskCoordinator                     │   │
│  │         (统一任务入口 + Session 绑定)            │   │
│  └─────────────────────────────────────────────────┘   │
│                              │                          │
│  ┌─────────────────────────────────────────────────┐   │
│  │  Session (执行上下文)                            │   │
│  │  - memory: 对话历史                             │   │
│  │  - tasks: 任务记录                              │   │
│  └─────────────────────────────────────────────────┘   │
│                              │                          │
│  ┌───────────────┐  ┌───────────────┐                  │
│  │ Agent Executor│  │ TaskScheduler │                  │
│  └───────────────┘  └───────────────┘                  │
└─────────────────────────────────────────────────────────┘
```

### 1.3 CLI/Server 分离架构

```
┌─────────────────┐         ┌─────────────────┐
│   CLI (本地)     │  HTTP   │  Server (远端)  │
│                 │ ──────► │                 │
│  python cli.py  │  SSE    │  python main.py │
│                 │ ◄────── │                 │
└─────────────────┘         └─────────────────┘

CLI: 最小依赖 (requests)
Server: 完整依赖 (fastapi, openai, etc.)
```

---

## 2. TaskCoordinator 统一任务入口

### 2.1 核心职责

TaskCoordinator 是 Server 端的统一任务入口，负责：

1. **绑定 Session 上下文** - 任务执行时自动关联会话
2. **恢复/保存记忆** - 自动恢复历史对话，保存新对话
3. **统一执行流程** - 单一入口管理所有任务执行
4. **支持多种执行模式** - 单 Agent / Workflow / Swarm

### 2.2 执行流程

```python
# 推荐的 API 入口
POST /api/v1/session/{session_id}/task

# TaskCoordinator 执行流程
1. 获取/创建 Session
2. 恢复记忆到 Agent
3. 执行任务
4. 保存记忆
5. 保存输出
```

### 2.3 使用示例

```python
from simple_agent.core.task_coordinator import get_coordinator

coordinator = get_coordinator()

result = coordinator.execute(
    session_id="s_abc123",
    agent_name="developer",
    input_text="写个函数"
)
# 自动恢复历史记忆、执行、保存记忆
```

---

## 3. Session 会话管理

### 3.1 会话类型

| 类型 | 说明 | 存储位置 |
|------|------|----------|
| TEMPORARY | 临时会话 | 内存 |
| PERSISTENT | 持久化会话 | 磁盘 (output/sessions/) |

### 3.2 会话绑定任务

```
Session
├── memory: 对话历史 (自动恢复到 Agent)
├── tasks: 任务记录
└── metadata: 元数据

任务执行流程:
1. 切换到 Session → 恢复 memory 到 Agent
2. Agent 执行任务
3. 保存对话到 Session.memory
4. 保存输出到 Session.tasks
```

---

## 4. API 端点

### 4.1 推荐入口

| 端点 | 说明 |
|------|------|
| `POST /session/{id}/task` | 在 Session 中执行任务（推荐）|
| `GET /agent/stream` | SSE 流式输出 |

### 4.2 传统端点

| 端点 | 说明 |
|------|------|
| `POST /agent/run` | 提交任务（后台执行）|
| `GET /task/{id}/status` | 查询状态 |
| `GET /session/list` | 列出会话 |
| `POST /session/create` | 创建会话 |
| `POST /session/switch` | 切换会话 |

---

## 5. 核心组件

### 5.1 用户界面层

**CLI** - 轻量客户端：
- 最小依赖 (requests)
- 流式输出 (SSE)
- 会话命令管理

**API 服务** - HTTP 接口：
- REST API + SSE
- Swagger 文档：`/docs`

### 5.2 协作编排层

**TaskCoordinator** - 统一任务入口：
- Session 绑定
- 记忆恢复/保存
- 执行模式选择

**SwarmOrchestrator** - 群体智能控制器：
- 任务分解
- Agent 分配
- 结果汇总

### 2.3 核心功能层

**Agent** - 基础代理：
- LLM 调用：与语言模型交互
- 工具执行：调用外部工具
- 记忆管理：维护对话历史
- 推理循环：思考 - 行动 - 观察

**Tools** - 工具集：
- 文件操作：`ReadFileTool`, `WriteFileTool`
- Bash 执行：`BashTool`
- 网络搜索：`WebSearchTool`
- HTTP 请求：`HttpTool`
- 推理工具：`TreeOfThought`, `IterativeOptimizer`

**Memory** - 记忆系统：
- 短期记忆：当前任务上下文
- 长期记忆：持久化存储
- 技能库：学习并复用技能

**SelfHealing** - 自愈系统：
- 熔断器：避免重复失败
- 降级策略：快速替代方案
- 记忆压缩：解决上下文过长
- Agent 池：快速切换备用 Agent

**ReflectionLearning** - 反思学习：
- 执行记录：详细记录性能指标
- 性能分析：识别瓶颈
- 优化建议：生成改进方案
- 经验复用：在类似任务中应用

---

## 3. 核心组件

### 3.1 Agent

```python
from simple_agent.core import Agent, OpenAILLM

llm = OpenAILLM()
agent = Agent(
    llm=llm,
    name="Developer",
    system_prompt="你是软件开发专家",
    tools=[...],
    max_iterations=20
)
```

### 3.2 SwarmOrchestrator

```python
from simple_agent.swarm import SwarmOrchestrator

orchestrator = SwarmOrchestrator(
    agent_pool=[agent1, agent2, ...],
    max_iterations=50,
    verbose=True
)
result = await orchestrator.solve("复杂任务")
```

### 3.3 TaskScheduler

```python
from simple_agent.core.dynamic_scheduler import create_scheduler, TaskPriority

scheduler = create_scheduler(agents=[...], max_concurrent=3)
scheduler.add_task("t1", "任务", required_skills=["coding"], priority=TaskPriority.HIGH)
results = await scheduler.schedule_and_execute(agent_pool=[...], parallel=True)
```

### 3.4 Blackboard

```python
from simple_agent.swarm import Blackboard

bb = Blackboard()
bb.write("key", "value", agent_id="Agent1")
result = bb.get("key")
context = bb.get_context(task)
```

---

## 4. 设计原理

### 4.1 模块化

每个组件有单一职责，通过接口交互：
- Agent 只关注任务执行
- Scheduler 只关注任务分配
- Orchestrator 只关注整体协调

### 4.2 可扩展

- **新 Agent**: 实现统一的 Agent 接口
- **新工具**: 继承 `BaseTool` 类
- **新协作模式**: 实现协作模式接口

### 4.3 容错性

- **熔断器**: 避免重复失败
- **重试机制**: 自动重试临时失败
- **降级策略**: 提供替代方案
- **增量保存**: 定期保存进度

### 4.4 可观测性

- **调试模式**: 详细执行日志
- **性能统计**: 耗时、成功率等
- **追踪记录**: 完整执行历史

---

## 5. 架构演进

### 阶段 1: Agent 能力增强
- ✅ 增强记忆系统
- ✅ 推理模式
- ✅ 技能学习

### 阶段 2: Swarm 核心
- ✅ 任务分解
- ✅ 智能调度
- ✅ 协作模式

### 阶段 3: 动态扩展
- ✅ 动态扩缩容
- ✅ 负载均衡
- ✅ 资源优化

### 阶段 4: 自愈系统
- ✅ 熔断器
- ✅ 降级策略
- ✅ 记忆压缩
- ✅ Agent 池
- ✅ 增量检查点

### 阶段 5: 反思学习
- ✅ 执行记录
- ✅ 性能分析
- ✅ 优化建议
- ✅ 经验存储

---

## 6. 相关文件

- **[01-QUICKSTART.md](./01-QUICKSTART.md)** - 快速开始
- **[03-USER-GUIDE.md](./03-USER-GUIDE.md)** - 使用指南
- **[04-DEVELOPMENT.md](./04-DEVELOPMENT.md)** - 开发指南
- **[05-ADVANCED.md](./05-ADVANCED.md)** - 高级功能
