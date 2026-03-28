# 多上下文空间设计文档

> 版本：1.0.0
> 日期：2026-03-28
> 作者：Claude Code

---

## 1. 概述

### 1.1 目标

将当前的 Session 绑定上下文升级为**多上下文空间架构**，支持：

- **分布式部署**：Server 无状态，上下文存储在 Redis
- **多用户隔离**：用户级别上下文独立
- **个性化**：用户偏好影响 Agent 行为
- **分层继承**：用户 → 会话 → 任务 → Agent

### 1.2 当前架构问题

```
Session 创建 → 注入上下文 → Agent 使用
        ↓
  单一上下文空间
  - 无法跨 Session 复用
  - 用户级别信息无法共享
  - 分布式需要 Session 复制
```

### 1.3 目标架构

```
┌─────────────────────────────────────────────────────────────┐
│                    ContextSpace                              │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  UserContext (用户级别)                               │  │
│  │  - 生命周期：永久（直到用户删除）                      │  │
│  │  - 存储：Redis                                        │  │
│  │  - 内容：偏好、权限、历史                             │  │
│  └──────────────────────────────────────────────────────┘  │
│                         ↓ 继承                              │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  SessionContext (会话级别)                            │  │
│  │  - 生命周期：会话期间                                  │  │
│  │  - 存储：Redis + 内存缓存                             │  │
│  │  - 内容：时间、地点、对话历史                         │  │
│  └──────────────────────────────────────────────────────┘  │
│                         ↓ 继承                              │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  TaskContext (任务级别)                               │  │
│  │  - 生命周期：任务执行期间                              │  │
│  │  - 存储：内存                                         │  │
│  │  - 内容：任务状态、中间结果                           │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

---

## 2. 核心概念

### 2.1 ContextSpace 基类

```python
class ContextSpace:
    """上下文空间基类"""

    def __init__(
        self,
        level: ContextLevel,
        parent: Optional["ContextSpace"] = None
    ):
        self.level = level
        self.parent = parent
        self._data: Dict[str, Any] = {}
        self._metadata: Dict[str, Any] = {}

    def get(self, key: str, default: Any = None) -> Any:
        """获取值（支持继承）"""
        if key in self._data:
            return self._data[key]
        if self.parent:
            return self.parent.get(key, default)
        return default

    def set(self, key: str, value: Any):
        """设置值（仅当前层级）"""
        self._data[key] = value

    def inherit(self, parent: "ContextSpace"):
        """继承父上下文"""
        self.parent = parent

    def merge(self, other: "ContextSpace") -> "ContextSpace":
        """合并两个上下文（当前优先）"""
        merged = ContextSpace(self.level, self.parent)
        if other.parent:
            merged._data.update(other.parent._data)
        merged._data.update(self._data)
        return merged

    def to_dict(self) -> Dict[str, Any]:
        """序列化"""
        return {
            "level": self.level.value,
            "data": self._data,
            "metadata": self._metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ContextSpace":
        """反序列化"""
        context = cls(ContextLevel(data["level"]))
        context._data = data.get("data", {})
        context._metadata = data.get("metadata", {})
        return context
```

### 2.2 ContextLevel 枚举

```python
from enum import Enum

class ContextLevel(Enum):
    """上下文层级"""
    USER = "user"           # 用户级别
    SESSION = "session"     # 会话级别
    TASK = "task"           # 任务级别
    AGENT = "agent"         # Agent 级别
```

### 2.3 具体实现类

#### UserContext

```python
class UserContext(ContextSpace):
    """用户上下文"""

    def __init__(self, user_id: str):
        super().__init__(ContextLevel.USER)
        self.user_id = user_id
        self._data = {
            # 用户偏好
            "preferences": {
                "language": "zh-CN",
                "timezone": "Asia/Shanghai",
                "default_agent": "cli",
            },
            # 权限
            "permissions": {
                "agents": ["cli", "planner", "developer"],
                "tools": ["*"],  # 或具体工具列表
            },
            # 历史统计
            "stats": {
                "total_sessions": 0,
                "favorite_agents": [],
            }
        }

    def get_preference(self, key: str, default: Any = None) -> Any:
        """获取用户偏好"""
        return self._data.get("preferences", {}).get(key, default)

    def has_permission(self, permission: str) -> bool:
        """检查权限"""
        perms = self._data.get("permissions", {})
        if "*" in perms.get("agents", []):
            return True
        return permission in perms.get("agents", [])
```

#### SessionContext

```python
class SessionContext(ContextSpace):
    """会话上下文"""

    def __init__(self, session_id: str, user_context: Optional[UserContext] = None):
        super().__init__(ContextLevel.SESSION, parent=user_context)
        self.session_id = session_id
        self._data = {
            # 时间信息（自动注入）
            "time": {
                "date": None,  # 自动填充
                "weekday": None,
                "timezone": None,
            },
            # 位置信息（自动注入）
            "location": {
                "city": None,
                "country": None,
            },
            # 对话历史
            "memory": [],
        }

    def inject_context(self, time_info: dict, location_info: dict):
        """注入上下文（时间、位置）"""
        self._data["time"] = time_info
        self._data["location"] = location_info

    def add_memory(self, message: dict):
        """添加对话记忆"""
        self._data["memory"].append(message)
```

#### TaskContext

```python
class TaskContext(ContextSpace):
    """任务上下文"""

    def __init__(self, task_id: str, session_context: SessionContext):
        super().__init__(ContextLevel.TASK, parent=session_context)
        self.task_id = task_id
        self._data = {
            # 任务状态
            "status": "pending",
            "iteration": 0,
            # 中间结果
            "intermediate_results": {},
            # 工具调用历史
            "tool_calls": [],
            # 生成的文件
            "files": [],
        }

    def add_tool_call(self, tool_name: str, arguments: dict, result: Any):
        """记录工具调用"""
        self._data["tool_calls"].append({
            "tool": tool_name,
            "arguments": arguments,
            "result": result,
            "timestamp": time.time(),
        })
```

---

## 3. 存储策略

### 3.1 分层存储

| 层级 | 存储位置 | TTL | 说明 |
|------|---------|-----|------|
| UserContext | Redis | 永久 | 用户偏好，跨会话保留 |
| SessionContext | Redis + 内存 | 24h | 会话数据，支持断线重连 |
| TaskContext | 内存 | 任务期间 | 临时数据，任务完成释放 |

### 3.2 Redis 存储格式

```
# 用户上下文
context:user:{user_id} → JSON

# 会话上下文
context:session:{session_id} → JSON

# 索引
context:user:{user_id}:sessions → SET {session_id, ...}
```

### 3.3 缓存策略

```python
class ContextCache:
    """上下文缓存"""

    def __init__(self, max_size: int = 1000):
        self._cache = LRUCache(max_size)
        self._redis = None  # 可选 Redis 后端

    def get(self, level: ContextLevel, id: str) -> Optional[ContextSpace]:
        # 1. 先查内存缓存
        cache_key = f"{level.value}:{id}"
        if cache_key in self._cache:
            return self._cache[cache_key]

        # 2. 再查 Redis
        if self._redis:
            data = self._redis.get(cache_key)
            if data:
                context = ContextSpace.from_dict(json.loads(data))
                self._cache[cache_key] = context
                return context

        return None

    def set(self, context: ContextSpace, ttl: Optional[int] = None):
        cache_key = f"{context.level.value}:{context.id}"

        # 内存缓存
        self._cache[cache_key] = context

        # Redis 持久化
        if self._redis:
            self._redis.setex(
                cache_key,
                ttl or 86400,  # 默认 24 小时
                json.dumps(context.to_dict())
            )
```

---

## 4. API 设计

### 4.1 ContextManager

```python
class ContextManager:
    """上下文管理器"""

    def __init__(self, cache: ContextCache):
        self.cache = cache

    def get_user_context(self, user_id: str) -> UserContext:
        """获取用户上下文"""
        context = self.cache.get(ContextLevel.USER, user_id)
        if not context:
            context = UserContext(user_id)
            self.cache.set(context, ttl=None)  # 永久
        return context

    def get_session_context(
        self,
        session_id: str,
        user_id: Optional[str] = None
    ) -> SessionContext:
        """获取会话上下文"""
        context = self.cache.get(ContextLevel.SESSION, session_id)
        if not context:
            user_context = self.get_user_context(user_id) if user_id else None
            context = SessionContext(session_id, user_context)
            self.cache.set(context, ttl=86400)  # 24 小时
        return context

    def get_task_context(
        self,
        task_id: str,
        session_id: str,
        user_id: Optional[str] = None
    ) -> TaskContext:
        """获取任务上下文"""
        session_context = self.get_session_context(session_id, user_id)
        return TaskContext(task_id, session_context)

    def build_agent_context(
        self,
        user_id: str,
        session_id: str,
        task_id: str
    ) -> Dict[str, Any]:
        """构建 Agent 完整上下文"""
        user = self.get_user_context(user_id)
        session = self.get_session_context(session_id, user_id)
        task = self.get_task_context(task_id, session_id, user_id)

        # 合并所有层级
        return {
            "user": user.to_dict(),
            "session": session.to_dict(),
            "task": task.to_dict(),
            # 扁平化常用字段
            "flat": {
                "language": user.get_preference("language"),
                "timezone": user.get_preference("timezone"),
                "date": session.get("time.date"),
                "location": session.get("location.city"),
            }
        }
```

### 4.2 REST API

```python
# 获取用户上下文
GET /api/v1/context/user/{user_id}

# 更新用户偏好
PUT /api/v1/context/user/{user_id}/preferences

# 获取会话上下文
GET /api/v1/context/session/{session_id}

# 更新会话上下文
PUT /api/v1/context/session/{session_id}

# 注入上下文（时间、位置）
POST /api/v1/context/session/{session_id}/inject
{
    "time": {"date": "2026-03-28", "weekday": "星期六"},
    "location": {"city": "北京", "country": "中国"}
}
```

---

## 5. 与现有架构集成

### 5.1 与 Memory 的关系

```
Memory (对话历史)
  - 存储在 SessionContext.data["memory"]
  - Memory 类不变，数据来源改为 ContextSpace

Agent 创建时：
  memory = Memory(system_prompt)
  context = context_manager.build_agent_context(...)
  memory.add_context(context["flat"])  # 注入扁平化上下文
```

### 5.2 与 Session 的关系

```
SessionOutputManager
  - 使用 ContextManager 管理上下文
  - Session.data 移到 SessionContext
  - Session.metadata 移到 UserContext
```

### 5.3 Agent 路由

```python
def route_agent(user_input: str, context: Dict[str, Any]) -> str:
    """基于上下文路由 Agent"""

    # 检查用户偏好
    preferred_agent = context["user"]["preferences"].get("default_agent")

    # 检查权限
    if not context["user"].get("permissions", {}).get("agents"):
        return "cli"  # 无权限，使用基础 Agent

    # 分析任务类型
    task_type = analyze_task(user_input)

    # 选择 Agent
    if task_type == "coding":
        return "developer"
    elif task_type == "planning":
        return "planner"
    else:
        return preferred_agent or "cli"
```

---

## 6. 分布式部署

### 6.1 架构图

```
┌─────────────────────────────────────────────────────────────┐
│                    Redis Cluster                             │
│  context:user:*                                             │
│  context:session:*                                          │
└─────────────────────────────────────────────────────────────┘
        │                   │                   │
        ▼                   ▼                   ▼
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Server 1  │     │   Server 2  │     │   Server 3  │
│  无状态     │     │  无状态     │     │  无状态     │
│  内存缓存   │     │  内存缓存   │     │  内存缓存   │
└─────────────┘     └─────────────┘     └─────────────┘
        │                   │                   │
        └───────────────────┼───────────────────┘
                            ▼
                    ┌─────────────┐
                    │  负载均衡   │
                    └─────────────┘
```

### 6.2 无状态 Server

```python
# Server 启动时不加载任何状态
# 所有上下文从 Redis 加载

app = FastAPI()
context_cache = ContextCache(redis_client)

@app.post("/api/v1/agent/run")
async def run_agent(request: AgentRunRequest):
    # 从 Redis 获取上下文
    context = context_cache.get_session_context(request.session_id)

    # 创建 Agent（无状态）
    agent = create_agent(request.agent_name)

    # 注入上下文
    agent.memory.add_context(context.to_flat_dict())

    # 执行
    result = agent.run(request.input)

    # 保存上下文变更
    context_cache.set(context)

    return {"result": result}
```

---

## 7. 迁移计划

### Phase 1：设计验证（当前）

- [x] 设计文档
- [ ] 核心类实现
- [ ] 单元测试

### Phase 2：本地集成

- [ ] 集成到 SessionOutputManager
- [ ] 集成到 Agent 创建流程
- [ ] 兼容性测试

### Phase 3：Redis 集成

- [ ] Redis 存储实现
- [ ] 缓存策略优化
- [ ] 分布式测试

### Phase 4：生产部署

- [ ] 性能测试
- [ ] 压力测试
- [ ] 监控告警

---

## 8. 性能考量

### 8.1 内存缓存大小

```
假设：
- 1000 并发用户
- 每个用户上下文 10KB
- 每个会话上下文 50KB

总内存：1000 * (10 + 50) = 60MB（可接受）
```

### 8.2 Redis 访问延迟

```
本地 Redis：~0.5ms
远程 Redis：~2-5ms

优化：
- 热点数据内存缓存
- 批量读写
- Pipeline
```

### 8.3 上下文大小限制

```python
MAX_CONTEXT_SIZE = {
    ContextLevel.USER: 10 * 1024,      # 10KB
    ContextLevel.SESSION: 50 * 1024,   # 50KB
    ContextLevel.TASK: 100 * 1024,     # 100KB
}
```

---

## 9. 安全考量

### 9.1 权限隔离

```python
# 用户只能访问自己的上下文
def get_user_context(user_id: str, requester_id: str) -> UserContext:
    if user_id != requester_id:
        raise PermissionError("无权访问其他用户上下文")
    return context_cache.get(ContextLevel.USER, user_id)
```

### 9.2 敏感数据加密

```python
# 敏感字段加密存储
SENSITIVE_FIELDS = ["api_key", "password", "token"]

def encrypt_sensitive(data: dict) -> dict:
    for field in SENSITIVE_FIELDS:
        if field in data:
            data[field] = encrypt(data[field])
    return data
```

---

## 10. 总结

多上下文空间架构通过分层继承和 Redis 存储，实现了：

- ✅ **分布式支持**：Server 无状态，可水平扩展
- ✅ **多用户隔离**：用户上下文独立，权限可控
- ✅ **个性化**：用户偏好影响 Agent 行为
- ✅ **高性能**：内存缓存 + Redis 持久化

是支持分布式和多用户的正确演进方向。