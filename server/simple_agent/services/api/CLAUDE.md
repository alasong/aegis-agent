# CLAUDE.md - API 服务层（Service）

> **优先级**：Service（覆盖 Domain 和 Root）
> **适用范围**：`simple_agent/services/api/` 目录下所有代码

---

## 1. 服务入口（Entry Points）

**OVERRIDES**: 无（补充 Root#1）

### 1.1 主要入口

| 入口 | 文件 | 用途 |
|------|------|------|
| `/v1/chat` | `routes.py` | 对话接口 |
| `/v1/tasks` | `routes.py` | 任务管理 |
| `/v1/agents` | `routes.py` | Agent 列表 |
| `/ws` | `websocket.py` | WebSocket 实时推送 |

### 1.2 启动方式

```bash
# 前台启动
./venv/bin/python -m simple_agent.services.api --port 8000

# 后台守护进程
./venv/bin/python cli.py --start
./venv/bin/python cli.py --status
./venv/bin/python cli.py --stop
```

---

## 2. 认证与授权（Authentication）

**OVERRIDES**: Root#3（细化）

### 2.1 API Key 认证

```python
# 请求头
Authorization: Bearer <api_key>

# 验证逻辑
from simple_agent.services.api.auth import verify_api_key

if not verify_api_key(request.headers.get("Authorization")):
    raise HTTPException(status_code=401, detail="Invalid API Key")
```

### 2.2 速率限制

```python
# 限制规则
RATE_LIMITS = {
    "chat": "60/minute",    # 对话接口
    "tasks": "30/minute",   # 任务管理
    "default": "100/minute"
}
```

---

## 3. 会话管理（Session Management）

### 3.1 会话生命周期

```
CREATED → ACTIVE → IDLE → EXPIRED
              ↓
           CLOSED
```

### 3.2 会话存储

```python
from simple_agent.services.session_output import SessionOutputManager, SessionType

manager = SessionOutputManager()

# 创建会话
session = manager.create_session(SessionType.PERSISTENT, "user1_session")

# 获取会话
session = manager.get_session(session_id)

# 保存输出
manager.save_output(task_id, input_text, result)

# 继续会话
manager.continue_session(session_id, message, agent)
```

### 3.3 会话过期

```python
DEFAULT_TTL = 3600  # 1 小时
MAX_TTL = 86400     # 24 小时
```

---

## 4. 用量追踪（Usage Tracking）

### 4.1 追踪内容

| 指标 | 说明 |
|------|------|
| `tokens_used` | Token 使用量 |
| `requests_count` | 请求数 |
| `execution_time` | 执行时长 |
| `agent_calls` | Agent 调用次数 |

### 4.2 追踪接口

```python
from simple_agent.services.usage_tracker import UsageTracker

tracker = UsageTracker()

# 记录使用
tracker.record(
    user_id="user1",
    session_id="session1",
    tokens_used=1000,
    execution_time=5.2
)

# 获取统计
stats = tracker.get_stats(user_id="user1")
```

---

## 5. 外部契约（External Contracts）

### 5.1 请求格式

```json
// POST /v1/chat
{
    "message": "用户消息",
    "session_id": "可选，已有会话ID",
    "agent_type": "可选，指定Agent类型",
    "config": {
        "verbose": true,
        "enable_sandbox": true
    }
}
```

### 5.2 响应格式

```json
{
    "success": true,
    "result": "Agent 响应内容",
    "session_id": "会话ID",
    "usage": {
        "tokens": 1000,
        "execution_time": 5.2
    }
}
```

### 5.3 错误响应

```json
{
    "success": false,
    "error": {
        "code": "AUTHENTICATION_ERROR",
        "message": "Invalid API Key"
    }
}
```

---

## 6. 数据变更与回滚（Data Changes）

### 6.1 会话数据

```python
# 变更前备份
backup = session.to_dict()

# 变更
session.update({"messages": new_messages})

# 回滚
session.restore(backup)
```

### 6.2 增量检查点

```python
from simple_agent.core.resilience.self_healing import get_coordinator

# 保存检查点
coordinator.save_increment(
    task_id="task_123",
    iteration=5,
    state={"messages": [...], "tool_results": [...]}
)

# 恢复检查点
state = coordinator.load_increment("task_123", iteration=5)
```

---

## 7. 业务不变量（Invariants）

| ID | 不变量 | 验证 |
|----|--------|------|
| I1 | 每个请求必须有有效 API Key | `verify_api_key()` |
| I2 | 会话必须存在才能使用 | `session_store.get()` |
| I3 | 速率限制不能超 | `rate_limiter.check()` |
| I4 | 响应时间 < 300s | 超时自动终止 |

---

## 8. 验收标准（Acceptance Criteria）

### 8.1 功能验收

```markdown
## Acceptance
- [ ] 认证正常：有效 API Key 通过，无效拒绝
- [ ] 会话持久化：重启后可恢复
- [ ] 速率限制生效：超限返回 429
- [ ] WebSocket 推送正常：实时收到消息
```

### 8.2 性能验收

```markdown
## Performance
- [ ] 响应时间 P99 < 30s
- [ ] 并发 100 请求正常
- [ ] 内存使用 < 2GB
```

---

## 9. 回归测试集（Regression）

修改 `services/api/` 目录必须跑：

```bash
./venv/bin/python -m pytest tests/test_api_server.py -v
./venv/bin/python -m pytest tests/test_session_store.py -v
```

---

## 10. API 文档

访问 `http://localhost:8000/docs` 查看 Swagger 文档。

---

## 11. Non-goals

本层不负责：
- Agent 逻辑 → 见 `core/CLAUDE.md`
- 任务调度 → 见 `swarm/CLAUDE.md`
- 工具实现 → 见 `tools/CLAUDE.md`