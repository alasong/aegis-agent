# Session-Based Output Architecture Design

> **Author**: Claude
> **Date**: 2026-03-27
> **Status**: Draft

---

## 1. Problem Statement

### Current Issues

1. **Mixed Session Concepts**: Memory persistence vs Task results are handled by different systems
2. **Output Not Tied to Session**: Output directory is task-based, not session-based
3. **No Continuation Support**: Can't resume interaction with a previous task's output
4. **No Temporary vs Persistent Distinction**: All sessions treated the same

### User Requirements

> "当前应该是基于会话的，所以输出件是基于会话的。这样后面可以继续交互。临时会话是不用持久化的。"

---

## 2. Design Goals

1. **Session-First Output**: All outputs organized by session
2. **Continuation Support**: Resume previous session with full context
3. **Session Types**: Temporary (memory-only) vs Persistent (disk storage)
4. **Unified Management**: Single source of truth for session state

---

## 3. Architecture Overview

### 3.1 Directory Structure

```
output/
├── sessions/                          # 持久化会话目录
│   ├── {session_id}/                  # 会话目录
│   │   ├── session.json               # 会话元数据
│   │   ├── memory.json                # 会话记忆（可选）
│   │   ├── tasks/                     # 任务输出
│   │   │   ├── {task_id}/
│   │   │   │   ├── result.txt         # 主结果
│   │   │   │   ├── result.json        # 结构化结果
│   │   │   │   ├── files/             # 生成的文件
│   │   │   │   └── workflow/          # 工作流记录
│   │   │   └── index.json             # 任务索引
│   │   └── exports/                   # 导出文件
│   └── index.json                     # 会话索引
│
└── temp/                              # 临时会话（内存中，重启丢失）
    └── {temp_session_id}/             # 仅运行时存在
        └── ...                         # 同上结构
```

### 3.2 Session Types

| Type | Storage | Lifetime | Use Case |
|------|---------|----------|----------|
| **Temporary** | Memory only | Until CLI exit | Quick tasks, one-off queries |
| **Persistent** | Disk | Until manual delete | Long-running projects, continued work |

### 3.3 Core Components

```
┌─────────────────────────────────────────────────────────────┐
│                    SessionOutputManager                      │
├─────────────────────────────────────────────────────────────┤
│  + create_session(type: SessionType) -> Session             │
│  + get_session(session_id: str) -> Optional[Session]        │
│  + switch_session(session_id: str) -> bool                  │
│  + close_session(session_id: str) -> bool                   │
│  + save_output(session_id, task_id, result) -> str          │
│  + get_outputs(session_id) -> List[TaskOutput]              │
│  + continue_session(session_id, message) -> Result          │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    Session (Data Model)                      │
├─────────────────────────────────────────────────────────────┤
│  + session_id: str                                           │
│  + session_type: SessionType (TEMPORARY | PERSISTENT)       │
│  + created_at: datetime                                      │
│  + updated_at: datetime                                      │
│  + memory: Optional[Memory]                                  │
│  + tasks: Dict[str, TaskOutput]                              │
│  + metadata: Dict[str, Any]                                  │
└─────────────────────────────────────────────────────────────┘
```

---

## 4. API Design

### 4.1 SessionOutputManager

```python
from enum import Enum
from dataclasses import dataclass, field
from typing import Optional, Dict, List, Any
from datetime import datetime

class SessionType(Enum):
    TEMPORARY = "temporary"      # 内存会话，不持久化
    PERSISTENT = "persistent"    # 持久化会话


@dataclass
class TaskOutput:
    """任务输出"""
    task_id: str
    input: str
    result: str
    files: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Session:
    """会话"""
    session_id: str
    session_type: SessionType
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    memory: Optional[List[Dict]] = None  # 消息历史
    tasks: Dict[str, TaskOutput] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def is_temporary(self) -> bool:
        return self.session_type == SessionType.TEMPORARY


class SessionOutputManager:
    """会话输出管理器"""

    def __init__(self, output_root: str = "./output"):
        self.output_root = output_root
        self._sessions: Dict[str, Session] = {}  # 内存缓存
        self._current_session: Optional[str] = None

    def create_session(
        self,
        session_type: SessionType = SessionType.TEMPORARY,
        session_id: Optional[str] = None
    ) -> Session:
        """创建新会话"""
        pass

    def get_session(self, session_id: str) -> Optional[Session]:
        """获取会话（从内存或磁盘）"""
        pass

    def switch_session(self, session_id: str) -> bool:
        """切换会话"""
        pass

    def save_output(
        self,
        task_id: str,
        input_text: str,
        result: str,
        files: Optional[List[str]] = None
    ) -> str:
        """保存任务输出到当前会话"""
        pass

    def get_outputs(self, session_id: str) -> List[TaskOutput]:
        """获取会话的所有输出"""
        pass

    def continue_session(
        self,
        session_id: str,
        message: str,
        agent: Any
    ) -> Any:
        """继续会话交互"""
        pass

    def close_session(self, session_id: str) -> bool:
        """关闭会话（持久化则保存，临时则丢弃）"""
        pass

    def promote_to_persistent(self, session_id: str) -> bool:
        """将临时会话升级为持久化会话"""
        pass
```

### 4.2 CLI Integration

```python
# CLI Commands
/session new [name] [--persistent]   # 创建新会话
/session continue <session_id>        # 继续已存在的会话
/session list                         # 列出所有持久化会话
/session promote                      # 临时会话 → 持久化会话
/session end                          # 结束当前会话

# 任务执行
> 帮我分析这个项目                     # 在当前会话中执行
> 继续完善上面的分析                   # 同一会话中继续

# 查看历史
/session history                      # 查看当前会话的所有任务
/session outputs <session_id>         # 查看指定会话的输出
```

---

## 5. Workflow

### 5.1 创建会话

```
用户启动 CLI
    │
    ├── 默认创建临时会话 (TEMPORARY)
    │   ├── session_id = "temp_{timestamp}"
    │   └── 存储在内存中
    │
    └── 用户可指定持久化
        └── /session new my_project --persistent
```

### 5.2 任务执行

```
用户输入任务
    │
    ├── 获取/创建当前会话
    │
    ├── 执行任务
    │   ├── Agent.run(task)
    │   └── 获取结果
    │
    ├── 保存输出到会话
    │   ├── session.save_output(task_id, result)
    │   └── 如果是持久化会话 → 写入磁盘
    │
    └── 返回结果
```

### 5.3 会话继续

```
/session continue <session_id>
    │
    ├── 从磁盘加载会话（如果是持久化）
    │   ├── session.json
    │   ├── memory.json
    │   └── tasks/index.json
    │
    ├── 恢复 Agent 记忆
    │   └── agent.memory.load(session.memory)
    │
    └── 设置为当前会话
```

---

## 6. File Formats

### 6.1 session.json

```json
{
  "session_id": "proj_analysis_20260327",
  "session_type": "persistent",
  "created_at": "2026-03-27T14:00:00",
  "updated_at": "2026-03-27T15:30:00",
  "metadata": {
    "description": "项目分析会话",
    "tags": ["analysis", "project"]
  }
}
```

### 6.2 tasks/index.json

```json
{
  "tasks": [
    {
      "task_id": "task_001",
      "input": "分析项目结构",
      "result_file": "task_001/result.json",
      "files": ["task_001/files/structure.md"],
      "created_at": "2026-03-27T14:05:00"
    },
    {
      "task_id": "task_002",
      "input": "继续完善上面的分析",
      "result_file": "task_002/result.json",
      "files": [],
      "created_at": "2026-03-27T14:30:00"
    }
  ]
}
```

---

## 7. Migration Path

### Phase 1: Implement SessionOutputManager

1. Create `simple_agent/core/session_output.py`
2. Implement SessionType, Session, TaskOutput data models
3. Implement SessionOutputManager with basic operations

### Phase 2: Integrate with CLI

1. Modify `cli_coordinator.py` to use SessionOutputManager
2. Update output directory structure
3. Add session-related CLI commands

### Phase 3: Deprecate Old Systems

1. Mark `core/session.py` as deprecated (use session_output.py)
2. Mark `services/session_store.py` as deprecated (use session_output.py)
3. Remove `cli_coordinator.py`'s SessionManager class

### Phase 4: Add Features

1. Session continuation with memory restoration
2. Session promotion (temporary → persistent)
3. Session export/import

---

## 8. Benefits

| Feature | Before | After |
|---------|--------|-------|
| Output Organization | Task-based, scattered | Session-based, organized |
| Session Continuation | Not supported | Full context restoration |
| Temporary Sessions | Not supported | Memory-only, auto cleanup |
| Persistent Sessions | Only memory | Full output persistence |
| Session Listing | Only memory sessions | All persistent sessions |

---

## 9. Questions

1. **Session ID Generation**: Auto-generate vs user-specified?
   - Proposal: Auto-generate with optional user-friendly alias

2. **Memory Size Limit**: How to handle large conversation history?
   - Proposal: Use existing memory compression + optional truncation

3. **Backward Compatibility**: How to handle existing output directory?
   - Proposal: Migration script or read-only access

4. **Multi-Agent Sessions**: How to handle multiple agents in one session?
   - Proposal: Each session has one primary agent, but can invoke sub-agents

---

## 10. Open Items

- [ ] Decide on session ID format (UUID vs timestamp vs custom)
- [ ] Define memory serialization format
- [ ] Design session export/import format
- [ ] Consider distributed session storage for API mode