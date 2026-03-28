"""
多上下文空间 - 支持分层继承的上下文管理

架构：
- UserContext (用户级别): 偏好、权限、历史
- SessionContext (会话级别): 时间、地点、对话历史
- TaskContext (任务级别): 任务状态、中间结果

继承关系：UserContext → SessionContext → TaskContext
"""

from enum import Enum
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, field
from datetime import datetime
import json
import time


class ContextLevel(Enum):
    """上下文层级"""
    USER = "user"           # 用户级别
    SESSION = "session"     # 会话级别
    TASK = "task"           # 任务级别
    AGENT = "agent"         # Agent 级别（横向切换）


class MemoryMode(Enum):
    """记忆模式"""
    SHARED = "shared"       # 共享 Session 记忆
    ISOLATED = "isolated"   # 独立记忆
    HYBRID = "hybrid"       # 混合模式（可读共享，写隔离）


class ContextSpace:
    """
    上下文空间基类

    支持分层继承，子上下文可覆盖父上下文的值
    """

    def __init__(
        self,
        level: ContextLevel,
        parent: Optional["ContextSpace"] = None
    ):
        self.level = level
        self.parent = parent
        self._data: Dict[str, Any] = {}
        self._metadata: Dict[str, Any] = {
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
        }

    @property
    def id(self) -> str:
        """上下文唯一标识（子类实现）"""
        return f"{self.level.value}_{id(self)}"

    def get(self, key: str, default: Any = None) -> Any:
        """
        获取值（支持继承）

        优先从当前层级获取，不存在则从父级获取
        """
        if key in self._data:
            return self._data[key]
        if self.parent:
            return self.parent.get(key, default)
        return default

    def set(self, key: str, value: Any):
        """设置值（仅当前层级）"""
        self._data[key] = value
        self._metadata["updated_at"] = datetime.now().isoformat()

    def delete(self, key: str) -> bool:
        """删除值（仅当前层级）"""
        if key in self._data:
            del self._data[key]
            self._metadata["updated_at"] = datetime.now().isoformat()
            return True
        return False

    def inherit(self, parent: "ContextSpace"):
        """继承父上下文"""
        self.parent = parent

    def merge(self, other: "ContextSpace") -> "ContextSpace":
        """
        合并两个上下文

        当前上下文优先（覆盖父级）
        """
        merged = ContextSpace(self.level, self.parent)

        # 先复制父级数据
        if other.parent:
            merged._data.update(other.parent._data)

        # 再复制 other 的数据
        merged._data.update(other._data)

        # 最后复制当前数据（覆盖）
        merged._data.update(self._data)

        return merged

    def to_dict(self) -> Dict[str, Any]:
        """序列化为字典"""
        return {
            "level": self.level.value,
            "data": self._data,
            "metadata": self._metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ContextSpace":
        """从字典反序列化"""
        context = cls(ContextLevel(data["level"]))
        context._data = data.get("data", {})
        context._metadata = data.get("metadata", {})
        return context

    def to_json(self) -> str:
        """序列化为 JSON"""
        return json.dumps(self.to_dict(), ensure_ascii=False)

    @classmethod
    def from_json(cls, json_str: str) -> "ContextSpace":
        """从 JSON 反序列化"""
        return cls.from_dict(json.loads(json_str))

    def to_flat_dict(self) -> Dict[str, Any]:
        """
        扁平化输出（包含所有继承的数据）

        用于注入到 Agent 的 system prompt
        """
        result = {}

        # 从父级开始收集
        if self.parent:
            result.update(self.parent.to_flat_dict())

        # 当前层级覆盖
        result.update(self._data)

        return result

    def keys(self) -> List[str]:
        """获取所有键（包括继承的）"""
        keys = set(self._data.keys())
        if self.parent:
            keys.update(self.parent.keys())
        return list(keys)

    def __repr__(self) -> str:
        return f"ContextSpace(level={self.level.value}, keys={len(self._data)})"


class UserContext(ContextSpace):
    """
    用户上下文

    生命周期：永久（直到用户删除）
    存储：Redis
    内容：偏好、权限、历史
    """

    def __init__(self, user_id: str, parent: Optional[ContextSpace] = None):
        super().__init__(ContextLevel.USER, parent)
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

    @property
    def id(self) -> str:
        return f"user:{self.user_id}"

    def get_preference(self, key: str, default: Any = None) -> Any:
        """获取用户偏好"""
        return self._data.get("preferences", {}).get(key, default)

    def set_preference(self, key: str, value: Any):
        """设置用户偏好"""
        if "preferences" not in self._data:
            self._data["preferences"] = {}
        self._data["preferences"][key] = value

    def has_permission(self, permission: str, permission_type: str = "agents") -> bool:
        """
        检查权限

        Args:
            permission: 权限名称
            permission_type: 权限类型 ("agents" 或 "tools")
        """
        perms = self._data.get("permissions", {}).get(permission_type, [])
        if "*" in perms:
            return True
        return permission in perms

    def grant_permission(self, permission: str, permission_type: str = "agents"):
        """授予权限"""
        if "permissions" not in self._data:
            self._data["permissions"] = {"agents": [], "tools": []}
        if permission_type not in self._data["permissions"]:
            self._data["permissions"][permission_type] = []
        if permission not in self._data["permissions"][permission_type]:
            self._data["permissions"][permission_type].append(permission)

    def revoke_permission(self, permission: str, permission_type: str = "agents"):
        """撤销权限"""
        perms = self._data.get("permissions", {}).get(permission_type, [])
        if permission in perms:
            perms.remove(permission)

    def record_session(self):
        """记录会话"""
        if "stats" not in self._data:
            self._data["stats"] = {"total_sessions": 0, "favorite_agents": []}
        self._data["stats"]["total_sessions"] = self._data["stats"].get("total_sessions", 0) + 1

    def to_dict(self) -> Dict[str, Any]:
        data = super().to_dict()
        data["user_id"] = self.user_id
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UserContext":
        context = cls(data["user_id"])
        context._data = data.get("data", {})
        context._metadata = data.get("metadata", {})
        return context


class SessionContext(ContextSpace):
    """
    会话上下文

    生命周期：会话期间
    存储：Redis + 内存缓存
    内容：时间、地点、对话历史
    """

    def __init__(
        self,
        session_id: str,
        user_context: Optional[UserContext] = None
    ):
        super().__init__(ContextLevel.SESSION, parent=user_context)
        self.session_id = session_id
        self._data = {
            # 时间信息（自动注入）
            "time": {
                "date": None,
                "weekday": None,
                "timezone": None,
            },
            # 位置信息（自动注入）
            "location": {
                "city": None,
                "region": None,
                "country": None,
            },
            # 对话历史（引用 Memory）
            "memory": [],
        }

    @property
    def id(self) -> str:
        return f"session:{self.session_id}"

    @property
    def user_id(self) -> Optional[str]:
        """获取关联的用户 ID"""
        if isinstance(self.parent, UserContext):
            return self.parent.user_id
        return None

    def inject_context(self, time_info: Optional[Dict] = None, location_info: Optional[Dict] = None):
        """
        注入上下文（时间、位置）

        Args:
            time_info: {"date": "2026-03-28", "weekday": "星期六", "timezone": "Asia/Shanghai"}
            location_info: {"city": "北京", "region": "北京", "country": "中国"}
        """
        if time_info:
            self._data["time"] = time_info
        if location_info:
            self._data["location"] = location_info

    def get_time(self) -> Dict[str, Any]:
        """获取时间信息"""
        return self._data.get("time", {})

    def get_location(self) -> Dict[str, Any]:
        """获取位置信息"""
        return self._data.get("location", {})

    def add_memory(self, message: Dict[str, Any]):
        """添加对话记忆"""
        if "memory" not in self._data:
            self._data["memory"] = []
        self._data["memory"].append(message)

    def get_memory(self) -> List[Dict[str, Any]]:
        """获取对话记忆"""
        return self._data.get("memory", [])

    def clear_memory(self):
        """清空对话记忆"""
        self._data["memory"] = []

    def to_context_string(self) -> str:
        """
        生成上下文字符串（用于注入 Agent）

        Returns:
            格式化的上下文字符串
        """
        parts = ["== 当前上下文 =="]

        time_info = self.get_time()
        if time_info.get("date"):
            parts.append(f"当前日期：{time_info.get('date')} {time_info.get('weekday', '')}")

        location_info = self.get_location()
        if location_info.get("city"):
            location_str = location_info.get("city")
            if location_info.get("country"):
                location_str += f"，{location_info.get('country')}"
            parts.append(f"当前位置：{location_str}")

        parts.append("== 上下文结束 ==")

        return "\n".join(parts)

    def to_dict(self) -> Dict[str, Any]:
        data = super().to_dict()
        data["session_id"] = self.session_id
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SessionContext":
        context = cls(data["session_id"])
        context._data = data.get("data", {})
        context._metadata = data.get("metadata", {})
        return context


class TaskContext(ContextSpace):
    """
    任务上下文

    生命周期：任务执行期间
    存储：内存
    内容：任务状态、中间结果、工具调用历史
    """

    def __init__(self, task_id: str, session_context: Optional[SessionContext] = None):
        super().__init__(ContextLevel.TASK, parent=session_context)
        self.task_id = task_id
        self._data = {
            # 任务状态
            "status": "pending",
            "iteration": 0,
            "max_iterations": 10,
            # 中间结果
            "intermediate_results": {},
            # 工具调用历史
            "tool_calls": [],
            # 生成的文件
            "files": [],
            # 错误信息
            "errors": [],
        }

    @property
    def id(self) -> str:
        return f"task:{self.task_id}"

    @property
    def session_id(self) -> Optional[str]:
        """获取关联的会话 ID"""
        if isinstance(self.parent, SessionContext):
            return self.parent.session_id
        return None

    @property
    def user_id(self) -> Optional[str]:
        """获取关联的用户 ID"""
        if isinstance(self.parent, SessionContext):
            return self.parent.user_id
        return None

    def start(self):
        """开始任务"""
        self._data["status"] = "running"
        self._data["started_at"] = datetime.now().isoformat()

    def complete(self):
        """完成任务"""
        self._data["status"] = "completed"
        self._data["completed_at"] = datetime.now().isoformat()

    def fail(self, error: str):
        """任务失败"""
        self._data["status"] = "failed"
        self._data["completed_at"] = datetime.now().isoformat()
        self._data["errors"].append({
            "error": error,
            "timestamp": datetime.now().isoformat(),
        })

    def increment_iteration(self):
        """增加迭代次数"""
        self._data["iteration"] += 1

    def is_max_iterations(self) -> bool:
        """是否达到最大迭代次数"""
        return self._data["iteration"] >= self._data["max_iterations"]

    def add_tool_call(
        self,
        tool_name: str,
        arguments: Dict[str, Any],
        result: Any,
        success: bool = True
    ):
        """记录工具调用"""
        self._data["tool_calls"].append({
            "tool": tool_name,
            "arguments": arguments,
            "result": result if success else None,
            "error": None if success else result,
            "success": success,
            "timestamp": time.time(),
        })

    def add_file(self, file_path: str):
        """添加生成的文件"""
        if file_path not in self._data["files"]:
            self._data["files"].append(file_path)

    def set_intermediate(self, key: str, value: Any):
        """设置中间结果"""
        self._data["intermediate_results"][key] = value

    def get_intermediate(self, key: str, default: Any = None) -> Any:
        """获取中间结果"""
        return self._data["intermediate_results"].get(key, default)

    def to_dict(self) -> Dict[str, Any]:
        data = super().to_dict()
        data["task_id"] = self.task_id
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TaskContext":
        context = cls(data["task_id"])
        context._data = data.get("data", {})
        context._metadata = data.get("metadata", {})
        return context


class ContextCache:
    """
    上下文缓存

    支持：
    - 内存 LRU 缓存
    - Redis 后端存储（可选）
    """

    def __init__(self, max_size: int = 1000, redis_client=None):
        """
        初始化缓存

        Args:
            max_size: 内存缓存最大条目数
            redis_client: Redis 客户端（可选）
        """
        self._cache: Dict[str, ContextSpace] = {}
        self._max_size = max_size
        self._redis = redis_client
        self._access_order: List[str] = []  # LRU 记录

    def _evict_if_needed(self):
        """LRU 淘汰"""
        while len(self._cache) >= self._max_size:
            # 删除最久未使用的
            if self._access_order:
                oldest = self._access_order.pop(0)
                if oldest in self._cache:
                    del self._cache[oldest]

    def _touch(self, key: str):
        """更新访问顺序"""
        if key in self._access_order:
            self._access_order.remove(key)
        self._access_order.append(key)

    def get(self, level: ContextLevel, id: str) -> Optional[ContextSpace]:
        """
        获取上下文

        先查内存缓存，再查 Redis
        """
        cache_key = f"{level.value}:{id}"

        # 内存缓存
        if cache_key in self._cache:
            self._touch(cache_key)
            return self._cache[cache_key]

        # Redis
        if self._redis:
            try:
                data = self._redis.get(cache_key)
                if data:
                    context = self._deserialize(level, json.loads(data))
                    self._cache[cache_key] = context
                    self._touch(cache_key)
                    return context
            except Exception:
                pass

        return None

    def set(self, context: ContextSpace, ttl: Optional[int] = None):
        """
        设置上下文

        Args:
            context: 上下文对象
            ttl: 过期时间（秒），None 表示不过期
        """
        cache_key = context.id

        # 内存缓存
        self._evict_if_needed()
        self._cache[cache_key] = context
        self._touch(cache_key)

        # Redis
        if self._redis:
            try:
                data = json.dumps(context.to_dict(), ensure_ascii=False)
                if ttl:
                    self._redis.setex(cache_key, ttl, data)
                else:
                    self._redis.set(cache_key, data)
            except Exception:
                pass

    def delete(self, level: ContextLevel, id: str):
        """删除上下文"""
        cache_key = f"{level.value}:{id}"

        # 内存
        if cache_key in self._cache:
            del self._cache[cache_key]
        if cache_key in self._access_order:
            self._access_order.remove(cache_key)

        # Redis
        if self._redis:
            try:
                self._redis.delete(cache_key)
            except Exception:
                pass

    def _deserialize(self, level: ContextLevel, data: Dict[str, Any]) -> ContextSpace:
        """根据层级反序列化"""
        if level == ContextLevel.USER:
            return UserContext.from_dict(data)
        elif level == ContextLevel.SESSION:
            return SessionContext.from_dict(data)
        elif level == ContextLevel.TASK:
            return TaskContext.from_dict(data)
        else:
            return ContextSpace.from_dict(data)


class ContextManager:
    """
    上下文管理器

    统一管理所有层级的上下文
    """

    def __init__(self, cache: Optional[ContextCache] = None):
        self.cache = cache or ContextCache()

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
        cache_key = f"{session_id}:{task_id}"
        context = self.cache.get(ContextLevel.TASK, cache_key)
        if not context:
            session_context = self.get_session_context(session_id, user_id)
            context = TaskContext(task_id, session_context)
            self.cache.set(context, ttl=3600)  # 1 小时
        return context

    def build_agent_context(
        self,
        user_id: Optional[str] = None,
        session_id: Optional[str] = None,
        task_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        构建 Agent 完整上下文

        Args:
            user_id: 用户 ID
            session_id: 会话 ID
            task_id: 任务 ID

        Returns:
            包含所有层级上下文的字典
        """
        result = {}

        # 用户上下文
        if user_id:
            user = self.get_user_context(user_id)
            result["user"] = user.to_dict()

        # 会话上下文
        if session_id:
            session = self.get_session_context(session_id, user_id)
            result["session"] = session.to_dict()

        # 任务上下文
        if task_id and session_id:
            task = self.get_task_context(task_id, session_id, user_id)
            result["task"] = task.to_dict()

        # 扁平化常用字段
        result["flat"] = self._flatten(result)

        return result

    def _flatten(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """扁平化常用字段"""
        flat = {}

        # 用户偏好
        if "user" in context:
            prefs = context["user"].get("data", {}).get("preferences", {})
            flat["language"] = prefs.get("language", "zh-CN")
            flat["timezone"] = prefs.get("timezone", "Asia/Shanghai")
            flat["default_agent"] = prefs.get("default_agent", "cli")

        # 会话上下文
        if "session" in context:
            data = context["session"].get("data", {})
            time_info = data.get("time", {})
            location_info = data.get("location", {})

            if time_info.get("date"):
                flat["date"] = time_info.get("date")
                flat["weekday"] = time_info.get("weekday", "")

            if location_info.get("city"):
                flat["location"] = location_info.get("city")

        return flat

    def create_session_with_context(
        self,
        session_id: str,
        user_id: Optional[str] = None,
        inject_time_location: bool = True
    ) -> SessionContext:
        """
        创建会话并注入上下文

        Args:
            session_id: 会话 ID
            user_id: 用户 ID
            inject_time_location: 是否注入时间和位置

        Returns:
            创建的会话上下文
        """
        session = self.get_session_context(session_id, user_id)

        # 注入时间和位置
        if inject_time_location and not session.get_time().get("date"):
            try:
                from simple_agent.tools.context_tool import GetContextTool
                context_result = GetContextTool().execute()
                if context_result.success:
                    # 解析上下文
                    content = context_result.output
                    # 简单解析
                    lines = content.split("\n")
                    time_info = {}
                    location_info = {}

                    for line in lines:
                        if "日期" in line:
                            parts = line.split("：")[-1].strip().split()
                            if len(parts) >= 1:
                                time_info["date"] = parts[0]
                            if len(parts) >= 2:
                                time_info["weekday"] = parts[1]
                        elif "位置" in line or "当前" in line and "位置" in line:
                            location_str = line.split("：")[-1].strip()
                            location_info["city"] = location_str.split("，")[0]

                    session.inject_context(time_info, location_info)
            except Exception:
                pass

        return session


# ============================================================================
# AgentContext - 横向上下文切换
# ============================================================================

@dataclass
class AgentConfig:
    """
    Agent 配置

    用于定义 Agent 的身份特征
    """
    agent_type: str
    system_prompt: str
    tools: List[str] = field(default_factory=list)
    max_iterations: int = 10
    llm_config: Optional[Dict[str, Any]] = None
    memory_mode: MemoryMode = MemoryMode.SHARED


class AgentContext(ContextSpace):
    """
    Agent 上下文 - 定义 Agent 身份

    横向切换：Agent 基座不动，切换上下文即可改变 Agent 身份

    支持三种记忆模式：
    - SHARED: 共享 Session 记忆（所有 Agent 看到相同对话历史）
    - ISOLATED: 独立记忆（每个 Agent 有专属记忆）
    - HYBRID: 混合模式（可读共享，写隔离）
    """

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
        self._isolated_memory: List[Dict[str, Any]] = []

    @property
    def id(self) -> str:
        return f"agent:{self._config.agent_type}"

    @property
    def agent_type(self) -> str:
        """Agent 类型"""
        return self._config.agent_type

    @property
    def memory_mode(self) -> MemoryMode:
        """记忆模式"""
        return self._config.memory_mode

    @property
    def system_prompt(self) -> str:
        """系统提示词"""
        return self._config.system_prompt

    @property
    def tools(self) -> List[str]:
        """可用工具列表"""
        return self._config.tools

    def get_memory(self) -> List[Dict[str, Any]]:
        """
        获取记忆（根据模式）

        SHARED: 返回 Session 记忆
        ISOLATED: 返回 Agent 专属记忆
        HYBRID: 返回共享记忆 + 私有记忆
        """
        if self._config.memory_mode == MemoryMode.SHARED:
            # 共享 Session 记忆
            if isinstance(self.parent, SessionContext):
                return self.parent.get_memory()
            return []

        elif self._config.memory_mode == MemoryMode.ISOLATED:
            # 独立记忆
            return self._isolated_memory.copy()

        else:  # HYBRID
            # 混合：共享记忆 + 私有记忆
            shared_memory = []
            if isinstance(self.parent, SessionContext):
                shared_memory = self.parent.get_memory()
            return shared_memory + self._isolated_memory

    def add_memory(self, message: Dict[str, Any]):
        """
        添加记忆

        SHARED: 写入 Session 记忆
        ISOLATED/HYBRID: 写入 Agent 专属记忆
        """
        if self._config.memory_mode == MemoryMode.SHARED:
            if isinstance(self.parent, SessionContext):
                self.parent.add_memory(message)
        else:
            # ISOLATED 或 HYBRID 都写入私有记忆
            self._isolated_memory.append(message)

    def clear_isolated_memory(self):
        """清空独立记忆"""
        self._isolated_memory = []

    def get_isolated_memory_count(self) -> int:
        """获取独立记忆数量"""
        return len(self._isolated_memory)

    def to_dict(self) -> Dict[str, Any]:
        data = super().to_dict()
        data["agent_type"] = self._config.agent_type
        data["isolated_memory_count"] = len(self._isolated_memory)
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AgentContext":
        config = AgentConfig(
            agent_type=data.get("agent_type", "unknown"),
            system_prompt=data.get("data", {}).get("system_prompt", ""),
            tools=data.get("data", {}).get("tools", []),
            max_iterations=data.get("data", {}).get("max_iterations", 10),
            llm_config=data.get("data", {}).get("llm_config"),
            memory_mode=MemoryMode(data.get("data", {}).get("memory_mode", "shared")),
        )
        context = cls(config)
        context._data = data.get("data", {})
        context._metadata = data.get("metadata", {})
        return context


class AgentContextFactory:
    """
    Agent 上下文工厂

    管理预定义的 Agent 配置模板
    """

    # 预定义模板
    _templates: Dict[str, AgentConfig] = {}

    @classmethod
    def _init_templates(cls):
        """初始化默认模板"""
        if cls._templates:
            return

        cls._templates = {
            "developer": AgentConfig(
                agent_type="developer",
                system_prompt="你是资深软件工程师，擅长编写高质量代码...",
                tools=["BashTool", "ReadFileTool", "WriteFileTool", "EditFileTool"],
                max_iterations=15,
                memory_mode=MemoryMode.SHARED,
            ),
            "tester": AgentConfig(
                agent_type="tester",
                system_prompt="你是资深测试工程师，擅长编写和执行测试...",
                tools=["BashTool", "ReadFileTool"],
                max_iterations=10,
                memory_mode=MemoryMode.SHARED,
            ),
            "reviewer": AgentConfig(
                agent_type="reviewer",
                system_prompt="你是代码审查专家，专注于代码质量、安全性和最佳实践...",
                tools=["ReadFileTool"],
                max_iterations=5,
                memory_mode=MemoryMode.ISOLATED,
            ),
            "cli": AgentConfig(
                agent_type="cli",
                system_prompt="你是 CLI Agent，能够执行各种命令和任务...",
                tools=["BashTool", "ReadFileTool", "WriteFileTool", "WebSearchTool", "GetContextTool", "InvokeAgentTool"],
                max_iterations=15,
                memory_mode=MemoryMode.SHARED,
            ),
            "planner": AgentConfig(
                agent_type="planner",
                system_prompt="你是规划专家，擅长分解任务和制定执行计划...",
                tools=["ReadFileTool", "WebSearchTool"],
                max_iterations=10,
                memory_mode=MemoryMode.SHARED,
            ),
        }

    @classmethod
    def create(
        cls,
        agent_type: str,
        parent: Optional[ContextSpace] = None
    ) -> AgentContext:
        """
        创建 Agent 上下文

        Args:
            agent_type: Agent 类型
            parent: 父上下文（通常是 SessionContext）

        Returns:
            AgentContext 实例
        """
        cls._init_templates()

        if agent_type not in cls._templates:
            raise ValueError(f"未知的 Agent 类型: {agent_type}")

        config = cls._templates[agent_type]
        return AgentContext(config, parent)

    @classmethod
    def register_template(cls, agent_type: str, config: AgentConfig):
        """
        注册自定义模板

        Args:
            agent_type: Agent 类型
            config: Agent 配置
        """
        cls._init_templates()
        cls._templates[agent_type] = config

    @classmethod
    def list_templates(cls) -> List[str]:
        """列出所有可用模板"""
        cls._init_templates()
        return list(cls._templates.keys())

    @classmethod
    def get_template(cls, agent_type: str) -> Optional[AgentConfig]:
        """获取模板配置"""
        cls._init_templates()
        return cls._templates.get(agent_type)