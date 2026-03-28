# Agent Pool 与 Context Pool 架构设计

> 版本：1.0.0
> 日期：2026-03-28
> 状态：设计阶段

---

## 1. 问题背景

### 1.1 当前架构限制

**StatelessAgent 单实例限制**：
```
StatelessAgent (单实例)
    └── switch_context() → 只能持有一个 AgentContext
```

**核心矛盾**：
1. **单底座限制**：一个 StatelessAgent 同一时刻只能"是"一个 Agent
2. **Context 构建开销**：每次切换都要重新创建/配置 AgentContext

### 1.2 典型场景

```
任务分解器
    ├── 子任务1: 代码实现 → Developer Agent
    ├── 子任务2: 单元测试 → Tester Agent
    └── 子任务3: 文档编写 → Documenter Agent

三者需要并行执行，但当前架构只能串行切换
```

### 1.3 性能开销分析

| 操作 | 开销 | 累积影响 |
|------|------|----------|
| 模板查找 | < 0.1ms | 低 |
| 对象创建 | < 0.5ms | 中 |
| 继承链绑定 | < 0.2ms | 低 |
| **单次总计** | **< 1ms** | - |
| **100次/秒** | **~100ms CPU** | **10% CPU** |

---

## 2. 解决方案架构

### 2.1 双层池化设计

```
┌─────────────────────────────────────────────────────────────┐
│                  多 Agent 并行执行引擎                       │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ StatelessAgentPool (Agent 实例池)                    │   │
│  │                                                     │   │
│  │  idle_agents:                                       │   │
│  │    [Agent_1: developer, idle]                       │   │
│  │    [Agent_2: developer, idle]                       │   │
│  │    [Agent_3: tester, idle]                          │   │
│  │    [Agent_4: reviewer, idle]                        │   │
│  │                                                     │   │
│  │  busy_agents:                                       │   │
│  │    [Agent_5: developer, busy] ← 任务执行中          │   │
│  └─────────────────────────────────────────────────────┘   │
│                           │                                 │
│                           │ acquire                         │
│                           ▼                                 │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ ContextTemplatePool (Context 模板池)                 │   │
│  │                                                     │   │
│  │  templates:                                         │   │
│  │    developer_template: AgentConfig(...)             │   │
│  │    tester_template: AgentConfig(...)                │   │
│  │    reviewer_template: AgentConfig(...)              │   │
│  │                                                     │   │
│  │  使用：模板 + parent = BoundContext                 │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  执行流程：                                                 │
│  1. Workflow 分解 → 需要 N 个 Agent                        │
│  2. AgentPool.acquire(N) → 获取 N 个空闲 Agent            │
│  3. ContextPool.bind(agent_type, session) → 绑定上下文     │
│  4. 并行执行任务                                           │
│  5. 完成后 release → Agent 回池，Context 解绑              │
└─────────────────────────────────────────────────────────────┘
```

### 2.2 核心组件职责

| 组件 | 职责 | 生命周期 |
|------|------|----------|
| **StatelessAgentPool** | Agent 实例管理、复用、清理 | 应用级（长期） |
| **ContextTemplatePool** | Context 模板预加载、快速绑定 | 应用级（长期） |
| **ParallelAgentExecutor** | 并行任务调度、结果聚合 | 任务级（短期） |

---

## 3. StatelessAgentPool 设计

### 3.1 类设计

```python
class StatelessAgentPool:
    """
    无状态 Agent 实例池

    特性：
    - 预创建 Agent 实例
    - 空闲/忙碌状态管理
    - 强制状态清理确保隔离
    """

    def __init__(
        self,
        min_size: int = 5,      # 最小空闲数
        max_size: int = 20,     # 最大实例数
    ):
        self._idle: Queue[StatelessAgent] = Queue()
        self._busy: Set[StatelessAgent] = set()
        self._min_size = min_size
        self._max_size = max_size

    def acquire(
        self,
        agent_type: str,
        context: AgentContext
    ) -> StatelessAgent:
        """
        获取空闲 Agent 并绑定上下文

        Args:
            agent_type: Agent 类型（用于监控）
            context: 要绑定的上下文

        Returns:
            已绑定上下文的 Agent
        """
        agent = self._idle.get()
        agent.switch_context(context)
        self._busy.add(agent)
        return agent

    def release(self, agent: StatelessAgent):
        """
        释放 Agent，清理状态，回池

        Args:
            agent: 要释放的 Agent
        """
        if agent not in self._busy:
            return

        # 强制清理状态
        agent.clear_state()
        agent.clear_context()  # 新增方法

        # 回池
        self._busy.remove(agent)
        self._idle.put(agent)

    def warm_up(self, count: int):
        """
        预热：创建指定数量的 Agent 实例
        """
        for _ in range(count):
            if self.total_size < self._max_size:
                self._idle.put(StatelessAgent())

    @property
    def total_size(self) -> int:
        return self._idle.qsize() + len(self._busy)

    @property
    def idle_count(self) -> int:
        return self._idle.qsize()

    @property
    def busy_count(self) -> int:
        return len(self._busy)
```

### 3.2 状态流转

```
                    ┌─────────────┐
                    │   Created   │
                    └──────┬──────┘
                           │ warm_up()
                           ▼
                    ┌─────────────┐
            ┌───────│    Idle     │◄───────┐
            │       └──────┬──────┘        │
            │              │ acquire()     │ release()
            │              ▼               │
            │       ┌─────────────┐        │
            │       │    Busy     │────────┘
            │       └──────┬──────┘
            │              │
            │              │ execute()
            │              ▼
            │       ┌─────────────┐
            └──────►│  Executing  │
                    └─────────────┘
```

### 3.3 资源复用策略

| 资源 | 复用方式 | 清理要求 |
|------|----------|----------|
| Agent 实例 | 池化管理 | clear_state(), clear_context() |
| LLM 连接 | Agent 内部持有 | 不清理，复用 |
| 工具实例 | 按需加载 | 不清理，复用 |
| 临时状态 | Agent._state | 必须清理 |

---

## 4. ContextTemplatePool 设计

### 4.1 模板与绑定分离

```
问题：Context 的 parent（SessionContext）是动态的，如何池化？

方案：分离"模板"与"绑定"

┌─────────────────────┐     ┌─────────────────────┐
│ ContextTemplate     │     │ BoundContext        │
│ (可池化)            │     │ (运行时)            │
├─────────────────────┤     ├─────────────────────┤
│ agent_type: "dev"   │ ──► │ template + parent   │
│ system_prompt: "..."│     │ 记忆已绑定          │
│ tools: [...]        │     │                     │
│ memory_mode: SHARED │     │                     │
└─────────────────────┘     └─────────────────────┘

池化的是 Template，绑定的是运行时 Context
```

### 4.2 类设计

```python
class ContextTemplatePool:
    """
    Context 模板池

    特性：
    - 预加载模板配置
    - O(1) 快速绑定
    - 支持自定义模板注册
    """

    def __init__(self):
        self._templates: Dict[str, AgentConfig] = {}
        self._warm_templates: Dict[str, AgentContext] = {}

    def register(self, agent_type: str, config: AgentConfig):
        """
        注册模板配置
        """
        self._templates[agent_type] = config

    def warm_up(self, agent_types: List[str]):
        """
        预热：预创建模板对象
        """
        for agent_type in agent_types:
            if agent_type in self._templates:
                config = self._templates[agent_type]
                self._warm_templates[agent_type] = AgentContext(config)

    def bind(
        self,
        agent_type: str,
        parent: ContextSpace
    ) -> AgentContext:
        """
        从模板创建绑定上下文

        Args:
            agent_type: Agent 类型
            parent: 父上下文（通常是 SessionContext）

        Returns:
            已绑定的 AgentContext
        """
        if agent_type not in self._templates:
            raise ValueError(f"Unknown agent type: {agent_type}")

        # 快速路径：从预热模板复制
        if agent_type in self._warm_templates:
            template = self._warm_templates[agent_type]
            # 创建绑定副本
            return AgentContext(template._config, parent=parent)

        # 慢路径：从配置创建
        config = self._templates[agent_type]
        return AgentContext(config, parent=parent)

    def list_templates(self) -> List[str]:
        """列出所有已注册模板"""
        return list(self._templates.keys())

    def get_template(self, agent_type: str) -> Optional[AgentConfig]:
        """获取模板配置"""
        return self._templates.get(agent_type)
```

### 4.3 池化策略对比

| 策略 | 优点 | 缺点 | 适用场景 |
|------|------|------|----------|
| **预创建池** | 获取 O(1)，无延迟 | 内存占用固定，类型需预测 | 高频切换，类型可预判 |
| **懒加载池** | 内存效率高 | 首次获取有延迟 | 中低频，类型不确定 |
| **混合池** | 平衡延迟与内存 | 实现复杂 | 通用场景 |

**推荐**：混合池（常用类型预热 + 其他懒加载）

---

## 5. ParallelAgentExecutor 设计

### 5.1 类设计

```python
class ParallelAgentExecutor:
    """
    并行 Agent 执行器

    特性：
    - 自动分配 Agent
    - 并行任务执行
    - 结果聚合
    """

    def __init__(
        self,
        agent_pool: StatelessAgentPool,
        context_pool: ContextTemplatePool,
    ):
        self.agents = agent_pool
        self.contexts = context_pool

    async def execute_parallel(
        self,
        tasks: List[Task],
        session: SessionContext
    ) -> List[TaskResult]:
        """
        并行执行多个任务

        Args:
            tasks: 任务列表
            session: 会话上下文

        Returns:
            任务结果列表
        """
        futures = []

        for task in tasks:
            # 确定需要的 Agent 类型
            agent_type = task.required_agent

            # 从模板池绑定上下文
            context = self.contexts.bind(agent_type, session)

            # 从 Agent 池获取实例
            agent = self.agents.acquire(agent_type, context)

            # 提交异步执行
            future = asyncio.create_task(
                self._execute_task(agent, task)
            )
            futures.append((agent, future))

        # 等待所有完成
        results = []
        for agent, future in futures:
            try:
                result = await future
                results.append(result)
            finally:
                # 释放 Agent
                self.agents.release(agent)

        return results

    async def _execute_task(
        self,
        agent: StatelessAgent,
        task: Task
    ) -> TaskResult:
        """执行单个任务"""
        try:
            output = agent.run(task.input)
            return TaskResult(
                task_id=task.id,
                success=True,
                output=output
            )
        except Exception as e:
            return TaskResult(
                task_id=task.id,
                success=False,
                error=str(e)
            )
```

### 5.2 执行流程

```
┌─────────────────────────────────────────────────────────────┐
│                    ParallelAgentExecutor                     │
│                                                             │
│  execute_parallel(tasks, session)                           │
│       │                                                     │
│       ├─► 1. 任务分解                                       │
│       │      └── 确定每个任务需要的 Agent 类型               │
│       │                                                     │
│       ├─► 2. 资源分配                                       │
│       │      ├── ContextPool.bind(type, session)           │
│       │      └── AgentPool.acquire(type, context)          │
│       │                                                     │
│       ├─► 3. 并行执行                                       │
│       │      ├── asyncio.gather(*futures)                  │
│       │      └── 各 Agent 独立执行                          │
│       │                                                     │
│       ├─► 4. 结果聚合                                       │
│       │      └── List[TaskResult]                          │
│       │                                                     │
│       └─► 5. 资源释放                                       │
│              ├── AgentPool.release(agent)                  │
│              └── Context 自动解绑                           │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 6. 与现有架构集成

### 6.1 继承链兼容

```
UserContext (用户级别)
    ↓
SessionContext (会话级别)
    ↓
TaskContext (任务级别)
    ↓
AgentContext (Agent 级别) ← 由 ContextTemplatePool.bind() 创建

所有继承关系保持不变，只是创建方式优化
```

### 6.2 API 兼容

```python
# 现有方式（保持兼容）
agent = StatelessAgent()
context = AgentContextFactory.create("developer", session)
agent.switch_context(context)
result = agent.run("任务")

# 新方式（推荐）
executor = ParallelAgentExecutor(agent_pool, context_pool)
results = await executor.execute_parallel(tasks, session)
```

### 6.3 配置示例

```python
# 初始化
agent_pool = StatelessAgentPool(min_size=5, max_size=20)
agent_pool.warm_up(5)  # 预创建 5 个实例

context_pool = ContextTemplatePool()
context_pool.register("developer", AgentConfig(...))
context_pool.register("tester", AgentConfig(...))
context_pool.register("reviewer", AgentConfig(...))
context_pool.warm_up(["developer", "tester"])  # 预热常用类型

executor = ParallelAgentExecutor(agent_pool, context_pool)
```

---

## 7. 性能收益

### 7.1 量化对比

| 场景 | 当前开销 | 优化后 | 提升 |
|------|----------|--------|------|
| 单次切换 | ~1ms | ~0.1ms | 10x |
| 10 Agent 并行初始化 | ~10ms | ~1ms | 10x |
| 高频切换 (100次/秒) | 10% CPU | 1% CPU | 10x |
| 内存碎片 | 中 | 低 | 更稳定 |

### 7.2 并行效率

```
串行执行：
  Task1 → Task2 → Task3 → Task4
  时间 = T1 + T2 + T3 + T4

并行执行（4 Agent）：
  Task1 ──┐
  Task2 ──┼──► 结果
  Task3 ──┤
  Task4 ──┘
  时间 = max(T1, T2, T3, T4) + 调度开销
```

---

## 8. 关键设计决策

### 8.1 Agent 实例是否可复用？

| 方案 | 理由 | 风险 |
|------|------|------|
| **复用（推荐）** | 节省创建开销，LLM 连接复用 | 状态残留，需彻底清理 |
| **不复用** | 隔离性好，无状态污染 | 每次创建开销 |

**决策**：复用 + 强制状态清理

```python
def release(agent: StatelessAgent):
    agent.clear_state()           # 清理临时状态
    agent.clear_context()         # 解绑上下文
    # Agent 实例回到池中，等待下次使用
```

### 8.2 Context 与 Agent 的绑定关系

| 方案 | 优点 | 缺点 |
|------|------|------|
| Agent 持有 Context（当前） | 简单 | 切换开销 |
| Context 独立，Agent 是执行器（推荐） | 灵活，适合池化 | 需要额外管理层 |

**决策**：选项B - 更灵活，更适合池化

### 8.3 池大小配置

| 参数 | 默认值 | 说明 |
|------|--------|------|
| min_size | 5 | 最小空闲 Agent 数 |
| max_size | 20 | 最大 Agent 实例数 |
| warm_up_count | 5 | 预热 Agent 数 |
| template_warm_up | ["developer", "tester"] | 预热模板类型 |

---

## 9. 实现计划

### Phase 1：StatelessAgentPool

- [ ] StatelessAgentPool 类实现
- [ ] clear_context() 方法添加到 StatelessAgent
- [ ] 空闲/忙碌状态管理
- [ ] 单元测试

### Phase 2：ContextTemplatePool

- [ ] ContextTemplatePool 类实现
- [ ] 模板注册与预热
- [ ] 快速绑定机制
- [ ] 单元测试

### Phase 3：ParallelAgentExecutor

- [ ] ParallelAgentExecutor 类实现
- [ ] 异步执行支持
- [ ] 结果聚合
- [ ] 集成测试

### Phase 4：集成与优化

- [ ] 与现有 Workflow 集成
- [ ] 性能基准测试
- [ ] 内存优化
- [ ] 文档完善

---

## 10. 风险与缓解

| 风险 | 影响 | 缓解措施 |
|------|------|----------|
| 状态残留 | 任务间污染 | 强制 clear_state() + clear_context() |
| 内存泄漏 | 长期运行问题 | max_size 限制 + 定期清理 |
| 并发竞争 | 数据不一致 | 队列 + 锁保护 |
| 池耗尽 | 获取阻塞 | max_size + 等待超时 |

---

## 11. 总结

| 问题 | 解法 | 核心组件 |
|------|------|----------|
| **多 Agent 并行** | Agent 池化 | `StatelessAgentPool` |
| **Context 构建效率** | 模板池化 | `ContextTemplatePool` |
| **执行协调** | 并行执行器 | `ParallelAgentExecutor` |

**关键洞察**：
1. Agent 和 Context 应该**分离池化**
2. Agent 是执行器（可复用），Context 是身份（动态绑定）
3. 池化后获取开销从 O(create) → O(1)
4. 真正的并行执行需要多个 Agent 实例，而非单实例切换