# AgentContext 设计文档 - 横向上下文切换

> 版本：1.0.0
> 日期：2026-03-28
> 作者：Claude Code

---

## 1. 概述

### 1.1 问题背景

当前架构中，Agent 实例与 Session 强绑定：

```
Session → Agent 实例 (创建后不可变)
  - system_prompt
  - tools
  - memory
```

**切换 Agent 需要**：
- 销毁旧 Agent
- 创建新 Agent
- 重新初始化资源

**问题**：
- Session 内 Agent 协作复杂
- 资源浪费（多次初始化）
- 记忆共享/隔离困难

### 1.2 解决方案

**横向上下文切换**：将 Agent 的"身份"从实例属性变为上下文属性。

```
Session → StatelessAgent (无状态基座)
              ↓
         AgentContext (可切换)
           ├── DeveloperContext
           ├── TesterContext
           └── ReviewerContext
```

**好处**：
- Agent 基座不动，切换上下文即可
- 同一 Session 内多 Agent 协作
- 灵活的记忆共享/隔离
- 资源效率高

---

## 2. 核心概念

### 2.1 AgentContext

AgentContext 定义 Agent 的"身份"，包括：

```python
class AgentContext(ContextSpace):
    """Agent 上下文 - 定义 Agent 身份"""

    agent_type: str           # Agent 类型
    system_prompt: str        # 系统提示词
    tools: List[str]          # 可用工具列表
    max_iterations: int       # 最大迭代次数
    llm_config: Dict          # LLM 配置
    memory_mode: MemoryMode   # 记忆模式
```

### 2.2 MemoryMode (记忆模式)

```python
class MemoryMode(Enum):
    """记忆模式"""
    SHARED = "shared"       # 共享 Session 记忆
    ISOLATED = "isolated"   # 独立记忆
    HYBRID = "hybrid"       # 混合模式（可读共享，写隔离）
```

### 2.3 StatelessAgent

无状态 Agent 基座：

```python
class StatelessAgent:
    """无状态 Agent 基座"""

    def __init__(self):
        self._context: Optional[AgentContext] = None
        self._llm = None  # 共享 LLM 连接

    def switch_context(self, context: AgentContext):
        """切换上下文 = 切换 Agent 身份"""
        self._validate_context(context)
        self._cleanup_state()
        self._context = context
        self._load_config()

    def run(self, user_input: str) -> str:
        """执行（从上下文读取配置）"""
        if not self._context:
            raise ValueError("No context set")
        # 执行逻辑...
```

---

## 3. 架构设计

### 3.1 上下文层级

```
┌─────────────────────────────────────────────────────────────┐
│                    ContextSpace Hierarchy                   │
│                                                            │
│  UserContext (用户级别)                                    │
│  - 偏好、权限、历史                                        │
│       ↓                                                    │
│  SessionContext (会话级别)                                 │
│  - 时间、地点、对话历史                                    │
│       ↓                                                    │
│  TaskContext (任务级别)                                    │
│  - 任务状态、中间结果                                      │
│       ↓                                                    │
│  AgentContext (Agent 级别) ← 横向切换                      │
│  ├── DeveloperContext                                      │
│  │   - system_prompt: "你是资深开发者..."                  │
│  │   - tools: [BashTool, WriteFileTool]                   │
│  │   - memory_mode: SHARED                                │
│  ├── TesterContext                                         │
│  │   - system_prompt: "你是测试专家..."                    │
│  │   - tools: [BashTool, ReadFileTool]                    │
│  │   - memory_mode: SHARED                                │
│  └── ReviewerContext                                       │
│      - system_prompt: "你是代码审查专家..."                │
│      - tools: [ReadFileTool]                              │
│      - memory_mode: ISOLATED                              │
└─────────────────────────────────────────────────────────────┘
```

### 3.2 横向切换流程

```
用户请求 → StatelessAgent
              │
              ├─→ 检查当前 AgentContext
              │
              ├─→ 决定是否切换
              │       │
              │       ├─→ 需要切换 → switch_context(new_context)
              │       │                   │
              │       │                   ├─→ 清理旧状态
              │       │                   ├─→ 加载新配置
              │       │                   └─→ 重置工具
              │       │
              │       └─→ 无需切换 → 继续
              │
              └─→ 执行 run(user_input)
                          │
                          ├─→ 从 context 读取 system_prompt
                          ├─→ 从 context 读取 tools
                          ├─→ 根据 memory_mode 处理记忆
                          └─→ 返回结果
```

### 3.3 记忆处理

#### SHARED 模式

```
SessionContext.memory = [用户消息, 助手回复, ...]
        ↓ 共享
DeveloperContext → 访问 SessionContext.memory
TesterContext    → 访问 SessionContext.memory
ReviewerContext  → 访问 SessionContext.memory

所有 Agent 看到相同对话历史
```

#### ISOLATED 模式

```
DeveloperContext.memory = [开发者专属记忆]
TesterContext.memory    = [测试者专属记忆]
ReviewerContext.memory  = [审查者专属记忆]

每个 Agent 有独立记忆，互不干扰
```

#### HYBRID 模式

```
读取：从 SessionContext.memory 读取（看到全局对话）
写入：写入 AgentContext.memory（私有笔记）

可以"看到全局"，但"笔记独立"
```

---

## 4. 详细设计

### 4.1 AgentContext 类

```python
from dataclasses import dataclass
from typing import Optional, Dict, Any, List
from enum import Enum

class MemoryMode(Enum):
    """记忆模式"""
    SHARED = "shared"       # 共享 Session 记忆
    ISOLATED = "isolated"   # 独立记忆
    HYBRID = "hybrid"       # 混合模式


@dataclass
class AgentConfig:
    """Agent 配置"""
    agent_type: str
    system_prompt: str
    tools: List[str]
    max_iterations: int = 10
    llm_config: Optional[Dict[str, Any]] = None
    memory_mode: MemoryMode = MemoryMode.SHARED


class AgentContext(ContextSpace):
    """Agent 上下文 - 定义 Agent 身份"""

    def __init__(
        self,
        config: AgentConfig,
        parent: Optional[ContextSpace] = None
    ):
        super().__init__(ContextLevel.AGENT, parent)
        self._config = config
        self._data = {
            "agent_type": config.agent_type,
            "system_prompt": config.system_prompt,
            "tools": config.tools,
            "max_iterations": config.max_iterations,
            "llm_config": config.llm_config or {},
            "memory_mode": config.memory_mode.value,
        }
        self._isolated_memory: List[Dict] = []  # ISOLATED 模式的记忆

    @property
    def agent_type(self) -> str:
        return self._config.agent_type

    @property
    def memory_mode(self) -> MemoryMode:
        return self._config.memory_mode

    def get_memory(self) -> List[Dict]:
        """获取记忆（根据模式）"""
        if self._config.memory_mode == MemoryMode.SHARED:
            # 共享 Session 记忆
            if isinstance(self.parent, SessionContext):
                return self.parent.get_memory()
            return []
        elif self._config.memory_mode == MemoryMode.ISOLATED:
            # 独立记忆
            return self._isolated_memory
        else:  # HYBRID
            # 混合：可读共享，写隔离
            if isinstance(self.parent, SessionContext):
                # 返回共享记忆的副本 + 私有记忆
                return self.parent.get_memory() + self._isolated_memory
            return self._isolated_memory

    def add_memory(self, message: Dict):
        """添加记忆"""
        if self._config.memory_mode in (MemoryMode.ISOLATED, MemoryMode.HYBRID):
            self._isolated_memory.append(message)
        elif self._config.memory_mode == MemoryMode.SHARED:
            if isinstance(self.parent, SessionContext):
                self.parent.add_memory(message)
```

### 4.2 StatelessAgent 类

```python
class StatelessAgent:
    """无状态 Agent 基座"""

    def __init__(self):
        self._context: Optional[AgentContext] = None
        self._llm = None
        self._tool_registry = None
        self._state: Dict[str, Any] = {}  # 临时状态

    def switch_context(self, context: AgentContext):
        """
        切换上下文

        Args:
            context: 新的 Agent 上下文
        """
        # 验证上下文
        self._validate_context(context)

        # 清理旧状态
        self._cleanup_state()

        # 切换上下文
        self._context = context

        # 加载配置
        self._load_config()

        print(f"[Agent] 切换到 {context.agent_type} 上下文")

    def _validate_context(self, context: AgentContext):
        """验证上下文有效性"""
        if not isinstance(context, AgentContext):
            raise ValueError("context 必须是 AgentContext 类型")

        # 检查必要的配置
        if not context.get("system_prompt"):
            raise ValueError("AgentContext 必须有 system_prompt")

        if not context.get("tools"):
            print("[警告] AgentContext 没有配置工具")

    def _cleanup_state(self):
        """清理临时状态"""
        self._state.clear()
        # 注意：不清理 LLM 连接，复用
        # 注意：不清理工具实例，复用

    def _load_config(self):
        """从上下文加载配置"""
        # 加载工具
        tools = self._context.get("tools", [])
        self._tool_registry = self._init_tools(tools)

        # 加载 LLM 配置
        llm_config = self._context.get("llm_config", {})
        if llm_config:
            self._llm = self._init_llm(llm_config)

    def run(self, user_input: str, verbose: bool = True) -> str:
        """
        执行任务

        Args:
            user_input: 用户输入
            verbose: 是否显示详细过程

        Returns:
            执行结果
        """
        if not self._context:
            raise ValueError("没有设置上下文，请先调用 switch_context()")

        # 获取配置
        system_prompt = self._context.get("system_prompt")
        max_iterations = self._context.get("max_iterations", 10)

        # 获取记忆
        memory = self._context.get_memory()

        # 执行（使用现有 Agent 逻辑）
        # ...

        return result
```

### 4.3 上下文工厂

```python
class AgentContextFactory:
    """Agent 上下文工厂"""

    _templates: Dict[str, AgentConfig] = {
        "developer": AgentConfig(
            agent_type="developer",
            system_prompt="你是资深软件工程师...",
            tools=["BashTool", "ReadFileTool", "WriteFileTool"],
            max_iterations=15,
            memory_mode=MemoryMode.SHARED,
        ),
        "tester": AgentConfig(
            agent_type="tester",
            system_prompt="你是资深测试工程师...",
            tools=["BashTool", "ReadFileTool"],
            max_iterations=10,
            memory_mode=MemoryMode.SHARED,
        ),
        "reviewer": AgentConfig(
            agent_type="reviewer",
            system_prompt="你是代码审查专家...",
            tools=["ReadFileTool"],
            max_iterations=5,
            memory_mode=MemoryMode.ISOLATED,
        ),
        "cli": AgentConfig(
            agent_type="cli",
            system_prompt="你是 CLI Agent...",
            tools=["GetContextTool", "WebSearchTool", "InvokeAgentTool"],
            max_iterations=15,
            memory_mode=MemoryMode.SHARED,
        ),
    }

    @classmethod
    def create(
        cls,
        agent_type: str,
        parent: Optional[ContextSpace] = None
    ) -> AgentContext:
        """创建 Agent 上下文"""
        if agent_type not in cls._templates:
            raise ValueError(f"未知的 Agent 类型: {agent_type}")

        config = cls._templates[agent_type]
        return AgentContext(config, parent)

    @classmethod
    def register_template(cls, agent_type: str, config: AgentConfig):
        """注册自定义模板"""
        cls._templates[agent_type] = config
```

---

## 5. 使用示例

### 5.1 基本切换

```python
# 创建无状态 Agent
agent = StatelessAgent()

# 切换到 Developer 上下文
dev_context = AgentContextFactory.create("developer", session_context)
agent.switch_context(dev_context)
code = agent.run("实现一个排序算法")

# 切换到 Tester 上下文（同一个 Agent 实例）
test_context = AgentContextFactory.create("tester", session_context)
agent.switch_context(test_context)
tests = agent.run(f"测试这个代码: {code}")

# 切换到 Reviewer 上下文
review_context = AgentContextFactory.create("reviewer", session_context)
agent.switch_context(review_context)
review = agent.run(f"审查代码和测试")
```

### 5.2 记忆模式

```python
# 共享记忆模式
dev_context = AgentContextFactory.create("developer", session)
# memory_mode = SHARED
# Developer 可以看到之前所有对话

test_context = AgentContextFactory.create("tester", session)
# Tester 也可以看到所有对话（包括 Developer 的）

# 独立记忆模式
review_context = AgentContext(
    AgentConfig(
        agent_type="reviewer",
        memory_mode=MemoryMode.ISOLATED,
        ...
    )
)
# Reviewer 有独立记忆，看不到其他 Agent 的对话
```

### 5.3 动态编排

```python
def develop_and_test(agent: StatelessAgent, feature: str):
    """开发并测试功能"""

    # 开发阶段
    agent.switch_context(AgentContextFactory.create("developer"))
    code = agent.run(f"开发功能: {feature}")

    # 测试阶段
    agent.switch_context(AgentContextFactory.create("tester"))
    tests = agent.run(f"为以下代码写测试:\n{code}")

    # 运行测试
    agent.switch_context(AgentContextFactory.create("developer"))
    result = agent.run(f"运行测试:\n{tests}")

    return result
```

---

## 6. 集成方案

### 6.1 与现有架构的兼容

```python
# 现有方式（保持兼容）
agent = create_agent("developer")
result = agent.run(user_input)

# 新方式（横向切换）
agent = StatelessAgent()
agent.switch_context(AgentContextFactory.create("developer"))
result = agent.run(user_input)
```

### 6.2 API 扩展

```python
# 获取当前 Agent 上下文
GET /api/v1/context/agent/current

# 切换 Agent 上下文
POST /api/v1/context/agent/switch
{
    "agent_type": "developer"
}

# 列出可用 Agent 上下文模板
GET /api/v1/context/agent/templates
```

### 6.3 Session 集成

```python
class SessionOutputManager:
    """会话输出管理器"""

    def get_or_create_agent_context(
        self,
        session_id: str,
        agent_type: str
    ) -> AgentContext:
        """获取或创建 Agent 上下文"""
        session = self.get_session(session_id)

        # 检查是否已有缓存
        cache_key = f"agent_context:{agent_type}"
        if cache_key in session.metadata:
            return AgentContext.from_dict(session.metadata[cache_key])

        # 创建新上下文
        context = AgentContextFactory.create(agent_type, session)
        session.metadata[cache_key] = context.to_dict()

        return context
```

---

## 7. 性能考量

### 7.1 资源复用

| 资源 | 传统方式 | 横向切换 |
|------|---------|---------|
| Agent 实例 | N 个 | 1 个 |
| LLM 连接 | N 个 | 1 个复用 |
| 工具实例 | N × M 个 | M 个复用 |
| 内存 | 高 | 低 |

### 7.2 切换开销

```
switch_context() 开销：
- 验证上下文：< 1ms
- 清理状态：< 1ms
- 加载配置：1-5ms（取决于工具数量）
- 总计：< 10ms

vs 创建新 Agent：
- 初始化 LLM：50-200ms
- 初始化工具：10-100ms
- 总计：100-300ms
```

---

## 8. 安全考量

### 8.1 上下文隔离

```python
# 防止上下文污染
def switch_context(self, context: AgentContext):
    # 验证权限
    if not self._check_permission(context):
        raise PermissionError("无权切换到此上下文")

    # 清理所有临时状态
    self._cleanup_state()

    # 强制重新加载配置
    self._load_config()
```

### 8.2 记忆隔离

```python
# ISOLATED 模式下，防止访问其他 Agent 记忆
def get_memory(self) -> List[Dict]:
    if self._config.memory_mode == MemoryMode.ISOLATED:
        return self._isolated_memory.copy()  # 返回副本
    ...
```

---

## 9. 测试策略

### 9.1 单元测试

- test_agent_context_create
- test_agent_context_memory_modes
- test_stateless_agent_switch_context
- test_stateless_agent_shared_memory
- test_stateless_agent_isolated_memory
- test_stateless_agent_hybrid_memory

### 9.2 集成测试

- test_session_with_agent_context
- test_multi_agent_workflow
- test_context_switch_in_conversation

### 9.3 性能测试

- test_switch_context_performance
- test_memory_mode_performance
- test_concurrent_switch

---

## 10. 迁移计划

### Phase 1：核心实现

- [ ] AgentContext 类
- [ ] StatelessAgent 类
- [ ] AgentContextFactory

### Phase 2：集成

- [ ] SessionOutputManager 集成
- [ ] API 路由扩展
- [ ] 测试覆盖

### Phase 3：优化

- [ ] 性能优化
- [ ] 内存优化
- [ ] 缓存策略

### Phase 4：文档

- [ ] API 文档
- [ ] 使用指南
- [ ] 最佳实践

---

## 11. 总结

AgentContext 横向切换架构实现了：

- ✅ Agent 基座不动，切换上下文即可
- ✅ 同一 Session 内多 Agent 协作
- ✅ 灵活的记忆共享/隔离
- ✅ 资源效率高
- ✅ 与现有架构兼容

这是对多上下文空间架构的**自然延伸**，让 Agent 成为真正的无状态执行引擎。