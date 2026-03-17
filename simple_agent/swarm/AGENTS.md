# AGENTS.md - 协作层（Swarm Domain）

> **优先级**：Domain（覆盖 Root）
> **适用范围**：`simple_agent/swarm/` 目录下所有代码

---

## 1. 任务调度（Task Scheduling）

**OVERRIDES**: 无（补充 Root#1）

### 1.1 任务生命周期

```
PENDING → ASSIGNED → RUNNING → [COMPLETED | FAILED]
              ↓
         BLOCKED（有未完成依赖）
```

### 1.2 任务属性

```python
@dataclass
class Task:
    id: str                    # 唯一标识
    description: str           # 任务描述
    required_skills: List[str] # 所需技能
    priority: TaskPriority     # 优先级
    dependencies: List[str]    # 依赖任务 ID
    status: TaskStatus         # 当前状态
```

### 1.3 调度算法

```
1. 过滤：status == PENDING
2. 排序：priority DESC, dependencies_count ASC
3. 分配：匹配 Agent 技能
4. 执行：并行/串行
```

---

## 2. 并行执行（Parallel Execution）

### 2.1 并行策略

| 条件 | 策略 | 实现 |
|------|------|------|
| 无依赖 | 并行 | `ParallelWorkflow` |
| 有依赖 | 拓扑排序 | `TaskSchedulerV2` |
| 混合 | 关键路径 | `TaskGraph` |

### 2.2 并发控制

```python
# 最大并发数
MAX_CONCURRENT = 5  # 可配置

# 超时控制
DEFAULT_TIMEOUT = 60.0  # 秒
```

### 2.3 错误处理

```python
# 并行执行时部分失败
continue_on_error = True  # 继续执行其他任务

# 结果汇总
completed = [t for t in tasks if t.status == COMPLETED]
failed = [t for t in tasks if t.status == FAILED]
```

---

## 3. 依赖管理（Dependency Management）

### 3.1 依赖图

```python
from simple_agent.swarm.task_scheduler import TaskGraph

graph = TaskGraph()
graph.build_from_tasks(tasks)

# 拓扑排序
execution_order = graph.topological_sort()

# 关键路径
critical_path = graph.get_critical_path()
```

### 3.2 依赖约束

```
A → B  表示 B 依赖 A

约束：
1. 无环：graph.is_dag() == True
2. 可达：所有任务最终可达
3. 单一入口：只有一个开始任务
```

---

## 4. Agent 匹配（Agent Matching）

### 4.1 匹配规则

```python
def match_agent(task: Task, agent_pool: List[Agent]) -> Optional[Agent]:
    """
    匹配算法：
    1. 技能匹配：task.required_skills ⊆ agent.skills
    2. 负载均衡：选择当前任务最少的 Agent
    3. 亲和性：相同 instance_id 优先
    """
    candidates = [a for a in agent_pool if skills_match(task, a)]
    if not candidates:
        return None
    return min(candidates, key=lambda a: a.current_tasks)
```

### 4.2 Invariants

| ID | 不变量 |
|----|--------|
| I1 | 一个任务只能分配给一个 Agent |
| I2 | Agent 负载不超过 max_concurrent |
| I3 | 无依赖任务可以并行分配 |

---

## 5. 协作模式（Collaboration Patterns）

### 5.1 支持模式

| 模式 | 类 | 用途 |
|------|-----|------|
| 结对编程 | `PairProgramming` | 代码实现 + 审查 |
| 头脑风暴 | `Brainstorm` | 方案设计 |
| 评审投票 | `ReviewVoting` | 决策选择 |
| 层级审批 | `HierarchicalApproval` | 重要决策 |

### 5.2 使用规范

```python
# 结对编程
pair = PairProgramming(developer, reviewer)
result = pair.execute("实现用户认证")

# 评审投票
voting = ReviewVoting([agent1, agent2, agent3])
decision = voting.execute("选择数据库方案")
```

---

## 6. 共享状态（Shared State）

### 6.1 Blackboard（共享黑板）

```python
from simple_agent.swarm.blackboard import Blackboard

blackboard = Blackboard()

# 写入
blackboard.write("architecture", {"type": "microservices"})

# 读取
arch = blackboard.read("architecture")

# 订阅
blackboard.subscribe("architecture", on_change_callback)
```

### 6.2 MessageBus（消息总线）

```python
from simple_agent.swarm.message_bus import MessageBus

bus = MessageBus()

# 发布
bus.publish("task.completed", {"task_id": "t1"})

# 订阅
bus.subscribe("task.*", handler)
```

---

## 7. SwarmOrchestrator 使用

### 7.1 Builder 模式

```python
from simple_agent.swarm.orchestrator import SwarmOrchestratorBuilder

swarm = (SwarmOrchestratorBuilder()
    .with_agents([agent1, agent2, agent3])
    .with_llm(llm)
    .with_max_concurrent(3)
    .with_verbose(True)
    .build())

result = await swarm.solve("复杂任务")
```

### 7.2 执行结果

```python
@dataclass
class SwarmResult:
    success: bool
    output: str
    tasks_completed: int
    tasks_failed: int
    total_iterations: int
    execution_time: float
    agent_stats: dict
```

---

## 8. 验证门禁（Gates）

**OVERRIDES**: Root#5（更严格）

```bash
# 必须通过
./venv/bin/python -m pytest tests/test_swarm_integration.py -v
./venv/bin/python -m pytest tests/test_workflow_parallel.py -v
./venv/bin/python -m pytest tests/test_task_scheduler.py -v
```

---

## 9. 回归测试集

修改 `swarm/` 目录必须跑：

```bash
./venv/bin/python -m pytest \
    tests/test_swarm_integration.py \
    tests/test_workflow_parallel.py \
    tests/test_task_scheduler.py \
    tests/test_scaling.py \
    -v
```

---

## 10. Non-goals

本层不负责：
- Agent 具体实现 → 见 `core/AGENTS.md`
- 工具具体实现 → 见 `tools/AGENTS.md`
- 任务内容分析 → 由 Agent 的 LLM 处理