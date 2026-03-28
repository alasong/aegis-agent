"""
Session Output Manager - 会话输出管理

核心设计:
1. 会话类型: 临时(TEMPORARY) vs 持久化(PERSISTENT)
2. 输出组织: 基于会话，支持继续交互
3. 统一管理: 单一入口管理所有会话状态
4. 自动命名: 基于任务内容或时间生成友好名称
5. 友好 ID: 短 ID + 可选别名

目录结构:
output/
├── sessions/                    # 持久化会话
│   └── {session_id}/
│       ├── session.json         # 会话元数据
│       ├── memory.json          # 对话历史（可选）
│       └── tasks/               # 任务输出
│           └── {task_id}/
│               └── result.txt
└── temp/                        # 临时会话（内存中）

用法:
  from simple_agent.services.session_output import SessionOutputManager, SessionType

  manager = SessionOutputManager()

  # 创建会话（自动命名）
  session = manager.create_session()  # 临时会话，自动生成名称
  session = manager.create_session(SessionType.PERSISTENT)  # 持久化

  # 保存输出
  manager.save_output(task_id, input_text, result, files)

  # 切换会话（自动恢复记忆）
  manager.switch_session(session_id, agent)

  # 升级临时会话
  manager.promote_to_persistent(session_id)
"""

import json
import os
import re
import uuid
import shutil
from datetime import datetime
from typing import Optional, Dict, List, Any
from dataclasses import dataclass, field, asdict
from pathlib import Path
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class SessionType(Enum):
    """会话类型"""
    TEMPORARY = "temporary"      # 内存会话，不持久化
    PERSISTENT = "persistent"    # 持久化会话


def generate_short_id() -> str:
    """生成短 ID（6位）"""
    return uuid.uuid4().hex[:6]


def generate_friendly_name(task_input: Optional[str] = None) -> str:
    """
    生成友好的会话名称

    Args:
        task_input: 任务输入，用于提取关键词

    Returns:
        友好的会话名称
    """
    timestamp = datetime.now().strftime("%m%d_%H%M")

    if task_input:
        # 提取英文单词作为关键词
        words = re.findall(r'[a-zA-Z]{3,}', task_input)
        if words:
            # 取前两个关键词
            keywords = '_'.join(words[:2]).lower()
            if len(keywords) > 20:
                keywords = keywords[:20]
            return f"{keywords}_{timestamp}"

        # 提取中文关键词（取前4个字）
        chinese = re.findall(r'[\u4e00-\u9fff]+', task_input)
        if chinese:
            keyword = chinese[0][:4]
            return f"{keyword}_{timestamp}"

    # 默认使用时间戳
    return f"session_{timestamp}"


@dataclass
class TaskOutput:
    """任务输出"""
    task_id: str
    input: str
    result: str
    files: List[str] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TaskOutput":
        return cls(**data)


@dataclass
class Session:
    """会话"""
    session_id: str
    session_type: SessionType
    name: str = ""  # 友好名称
    alias: Optional[str] = None  # 别名（用户可设置）
    summary: str = ""  # 会话摘要
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())
    memory: Optional[List[Dict]] = None  # 消息历史
    tasks: Dict[str, TaskOutput] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def is_temporary(self) -> bool:
        return self.session_type == SessionType.TEMPORARY

    def is_persistent(self) -> bool:
        return self.session_type == SessionType.PERSISTENT

    def get_display_name(self) -> str:
        """获取显示名称（优先别名 > 名称 > ID）"""
        if self.alias:
            return self.alias
        if self.name:
            return self.name
        return self.session_id

    def update_summary(self):
        """根据任务更新会话摘要"""
        if self.tasks:
            first_task = list(self.tasks.values())[0]
            self.summary = first_task.input[:50]
            if len(first_task.input) > 50:
                self.summary += "..."

    def to_dict(self) -> Dict[str, Any]:
        return {
            "session_id": self.session_id,
            "session_type": self.session_type.value,
            "name": self.name,
            "alias": self.alias,
            "summary": self.summary,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "memory": self.memory,
            "tasks": {k: v.to_dict() for k, v in self.tasks.items()},
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Session":
        tasks = {}
        for task_id, task_data in data.get("tasks", {}).items():
            tasks[task_id] = TaskOutput.from_dict(task_data)

        return cls(
            session_id=data["session_id"],
            session_type=SessionType(data["session_type"]),
            name=data.get("name", ""),
            alias=data.get("alias"),
            summary=data.get("summary", ""),
            created_at=data.get("created_at", datetime.now().isoformat()),
            updated_at=data.get("updated_at", datetime.now().isoformat()),
            memory=data.get("memory"),
            tasks=tasks,
            metadata=data.get("metadata", {}),
        )


class SessionOutputManager:
    """会话输出管理器"""

    def __init__(self, output_root: str = "./output"):
        self.output_root = output_root
        self.sessions_dir = os.path.join(output_root, "sessions")
        self._sessions: Dict[str, Session] = {}  # 内存缓存（包括临时和已加载的持久化）
        self._alias_map: Dict[str, str] = {}  # 别名到 session_id 的映射
        self._current_session: Optional[str] = None

        # 确保目录存在
        os.makedirs(self.sessions_dir, exist_ok=True)

    def _generate_session_id(self, session_type: SessionType) -> str:
        """生成会话ID（短格式）"""
        prefix = "t" if session_type == SessionType.TEMPORARY else "s"
        return f"{prefix}_{generate_short_id()}"

    def create_session(
        self,
        session_type: SessionType = SessionType.TEMPORARY,
        session_id: Optional[str] = None,
        name: Optional[str] = None,
        task_input: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        inject_context: bool = True
    ) -> Session:
        """
        创建新会话

        Args:
            session_type: 会话类型
            session_id: 可选的会话ID（不指定则自动生成）
            name: 友好名称（不指定则自动生成）
            task_input: 任务输入（用于自动命名）
            metadata: 会话元数据
            inject_context: 是否注入上下文（时间、位置）

        Returns:
            创建的会话
        """
        if session_id is None:
            session_id = self._generate_session_id(session_type)

        if name is None:
            name = generate_friendly_name(task_input)

        session = Session(
            session_id=session_id,
            session_type=session_type,
            name=name,
            metadata=metadata or {},
        )

        # 注入上下文（时间、位置）
        if inject_context:
            try:
                from simple_agent.tools.context_tool import GetContextTool
                context_result = GetContextTool().execute()
                if context_result.success:
                    # 存储到 session 的 memory 中
                    if session.memory is None:
                        session.memory = []
                    session.memory.insert(0, {
                        "role": "system",
                        "content": context_result.output,
                        "priority": "high"  # 标记为高优先级
                    })
                    session.metadata["context"] = context_result.output
                    logger.info(f"[SessionOutput] 上下文注入: {context_result.output[:50]}...")
            except Exception as e:
                logger.warning(f"[SessionOutput] 上下文注入失败: {e}")

        self._sessions[session_id] = session
        self._current_session = session_id

        # 如果是持久化会话，立即创建目录
        if session_type == SessionType.PERSISTENT:
            self._create_session_dir(session_id)
            self._save_session_meta(session)

        logger.info(f"[SessionOutput] 创建会话: {session_id} ({session_type.value}) [{name}]")
        return session

    def _create_session_dir(self, session_id: str) -> str:
        """创建会话目录"""
        session_dir = os.path.join(self.sessions_dir, session_id)
        tasks_dir = os.path.join(session_dir, "tasks")
        os.makedirs(tasks_dir, exist_ok=True)
        return session_dir

    def _get_session_dir(self, session_id: str) -> str:
        """获取会话目录路径"""
        return os.path.join(self.sessions_dir, session_id)

    def _save_session_meta(self, session: Session):
        """保存会话元数据"""
        if session.is_temporary():
            return  # 临时会话不保存

        session_dir = self._get_session_dir(session.session_id)
        meta_file = os.path.join(session_dir, "session.json")

        with open(meta_file, "w", encoding="utf-8") as f:
            json.dump(session.to_dict(), f, indent=2, ensure_ascii=False)

        logger.debug(f"[SessionOutput] 保存会话元数据: {session.session_id}")

    def _load_session(self, session_id: str) -> Optional[Session]:
        """从磁盘加载会话"""
        session_dir = self._get_session_dir(session_id)
        meta_file = os.path.join(session_dir, "session.json")

        if not os.path.exists(meta_file):
            return None

        try:
            with open(meta_file, "r", encoding="utf-8") as f:
                data = json.load(f)

            session = Session.from_dict(data)

            # 加载任务索引
            tasks_index_file = os.path.join(session_dir, "tasks", "index.json")
            if os.path.exists(tasks_index_file):
                with open(tasks_index_file, "r", encoding="utf-8") as f:
                    tasks_data = json.load(f)
                    for task_id, task_dict in tasks_data.get("tasks", {}).items():
                        session.tasks[task_id] = TaskOutput.from_dict(task_dict)

            # 加载记忆
            memory_file = os.path.join(session_dir, "memory.json")
            if os.path.exists(memory_file):
                with open(memory_file, "r", encoding="utf-8") as f:
                    session.memory = json.load(f)

            # 更新别名映射
            if session.alias:
                self._alias_map[session.alias] = session.session_id

            return session

        except (json.JSONDecodeError, KeyError, IOError) as e:
            logger.error(f"[SessionOutput] 加载会话失败: {session_id}, 错误: {e}")
            return None

    def _resolve_session_id(self, session_ref: str) -> Optional[str]:
        """
        解析会话引用（支持 ID、别名、名称）

        Args:
            session_ref: 会话引用（ID、别名或名称）

        Returns:
            会话 ID
        """
        # 直接匹配 ID
        if session_ref in self._sessions:
            return session_ref

        # 检查别名
        if session_ref in self._alias_map:
            return self._alias_map[session_ref]

        # 按名称搜索
        for sid, session in self._sessions.items():
            if session.name == session_ref or session.session_id == session_ref:
                return sid

        return None

    def get_session(self, session_ref: str) -> Optional[Session]:
        """
        获取会话（从内存或磁盘）

        Args:
            session_ref: 会话引用（ID、别名或名称）

        Returns:
            会话对象，不存在返回None
        """
        session_id = self._resolve_session_id(session_ref)
        if not session_id:
            # 尝试从磁盘加载
            session = self._load_session(session_ref)
            if session:
                self._sessions[session.session_id] = session
                return session
            return None

        return self._sessions.get(session_id)

    def get_current_session(self) -> Optional[Session]:
        """获取当前会话"""
        if self._current_session:
            return self._sessions.get(self._current_session)
        return None

    def switch_session(self, session_ref: str, agent: Any = None) -> bool:
        """
        切换会话（自动恢复记忆）

        Args:
            session_ref: 会话引用（ID、别名或名称）
            agent: Agent 实例（用于恢复记忆）

        Returns:
            是否成功
        """
        session = self.get_session(session_ref)
        if not session:
            # 尝试从磁盘加载
            session = self._load_session(session_ref)
            if session:
                self._sessions[session.session_id] = session
            else:
                return False

        self._current_session = session.session_id

        # 恢复记忆到 Agent
        if agent and session.memory:
            if hasattr(agent, "memory"):
                if hasattr(agent.memory, "load_messages"):
                    agent.memory.load_messages(session.memory)
                elif hasattr(agent.memory, "messages"):
                    agent.memory.messages = session.memory
                elif hasattr(agent.memory, "clear") and hasattr(agent.memory, "add_user"):
                    agent.memory.clear()
                    for msg in session.memory:
                        role = msg.get("role", "user")
                        content = msg.get("content", "")
                        if role == "user":
                            agent.memory.add_user(content)
                        elif role == "assistant":
                            agent.memory.add_assistant(content)

        logger.info(f"[SessionOutput] 切换到会话: {session.session_id} [{session.name}]")
        return True

    def save_output(
        self,
        task_id: str,
        input_text: str,
        result: str,
        files: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        保存任务输出到当前会话

        Args:
            task_id: 任务ID
            input_text: 输入文本
            result: 执行结果
            files: 生成的文件列表
            metadata: 元数据

        Returns:
            输出路径（持久化会话）或空字符串（临时会话）
        """
        session = self.get_current_session()
        if not session:
            # 自动创建临时会话（带自动命名）
            session = self.create_session(
                SessionType.TEMPORARY,
                task_input=input_text
            )

        # 创建任务输出
        task_output = TaskOutput(
            task_id=task_id,
            input=input_text,
            result=result,
            files=files or [],
            metadata=metadata or {},
        )

        session.tasks[task_id] = task_output
        session.updated_at = datetime.now().isoformat()

        # 更新会话摘要
        if not session.summary:
            session.update_summary()

        output_path = ""

        # 持久化会话：写入磁盘
        if session.is_persistent():
            output_path = self._save_task_to_disk(session, task_output)
            self._save_session_meta(session)
            self._save_tasks_index(session)

        logger.info(f"[SessionOutput] 保存任务输出: {task_id} -> {session.session_id}")
        return output_path

    def _save_task_to_disk(self, session: Session, task_output: TaskOutput) -> str:
        """保存任务到磁盘"""
        session_dir = self._get_session_dir(session.session_id)
        task_dir = os.path.join(session_dir, "tasks", task_output.task_id)
        os.makedirs(task_dir, exist_ok=True)

        # 保存结果文本
        result_file = os.path.join(task_dir, "result.txt")
        with open(result_file, "w", encoding="utf-8") as f:
            f.write(f"# 输入\n{task_output.input}\n\n")
            f.write(f"# 时间\n{task_output.created_at}\n\n")
            f.write(f"# 结果\n{task_output.result}\n")

        # 保存结构化结果
        result_json = os.path.join(task_dir, "result.json")
        with open(result_json, "w", encoding="utf-8") as f:
            json.dump(task_output.to_dict(), f, indent=2, ensure_ascii=False)

        return task_dir

    def _save_tasks_index(self, session: Session):
        """保存任务索引"""
        if session.is_temporary():
            return

        session_dir = self._get_session_dir(session.session_id)
        index_file = os.path.join(session_dir, "tasks", "index.json")

        tasks_data = {
            "tasks": {k: v.to_dict() for k, v in session.tasks.items()}
        }

        with open(index_file, "w", encoding="utf-8") as f:
            json.dump(tasks_data, f, indent=2, ensure_ascii=False)

    def save_memory(self, messages: List[Dict]) -> bool:
        """
        保存会话记忆

        Args:
            messages: 消息列表

        Returns:
            是否成功
        """
        session = self.get_current_session()
        if not session:
            return False

        session.memory = messages
        session.updated_at = datetime.now().isoformat()

        if session.is_persistent():
            session_dir = self._get_session_dir(session.session_id)
            memory_file = os.path.join(session_dir, "memory.json")

            with open(memory_file, "w", encoding="utf-8") as f:
                json.dump(messages, f, indent=2, ensure_ascii=False)

            self._save_session_meta(session)

        return True

    def get_outputs(self, session_ref: Optional[str] = None) -> List[TaskOutput]:
        """
        获取会话的所有输出

        Args:
            session_ref: 会话引用，None则使用当前会话

        Returns:
            任务输出列表
        """
        if session_ref:
            session = self.get_session(session_ref)
        else:
            session = self.get_current_session()

        if not session:
            return []

        return list(session.tasks.values())

    def promote_to_persistent(self, session_ref: Optional[str] = None) -> bool:
        """
        将临时会话升级为持久化会话

        Args:
            session_ref: 会话引用，None则使用当前会话

        Returns:
            是否成功
        """
        if session_ref:
            session = self.get_session(session_ref)
        else:
            session = self.get_current_session()

        if not session:
            return False

        if session.is_persistent():
            return True  # 已经是持久化的

        # 升级
        old_id = session.session_id
        new_id = f"s_{generate_short_id()}"

        session.session_id = new_id
        session.session_type = SessionType.PERSISTENT

        # 创建目录并保存
        self._create_session_dir(new_id)
        self._save_session_meta(session)
        self._save_tasks_index(session)

        # 保存记忆
        if session.memory:
            session_dir = self._get_session_dir(new_id)
            memory_file = os.path.join(session_dir, "memory.json")
            with open(memory_file, "w", encoding="utf-8") as f:
                json.dump(session.memory, f, indent=2, ensure_ascii=False)

        # 更新缓存
        del self._sessions[old_id]
        self._sessions[new_id] = session

        if self._current_session == old_id:
            self._current_session = new_id

        logger.info(f"[SessionOutput] 升级会话: {old_id} -> {new_id}")
        return True

    def set_alias(self, session_ref: str, alias: str) -> bool:
        """
        设置会话别名

        Args:
            session_ref: 会话引用
            alias: 别名

        Returns:
            是否成功
        """
        session = self.get_session(session_ref)
        if not session:
            return False

        # 移除旧别名
        if session.alias and session.alias in self._alias_map:
            del self._alias_map[session.alias]

        session.alias = alias
        self._alias_map[alias] = session.session_id

        if session.is_persistent():
            self._save_session_meta(session)

        return True

    def delete_session(self, session_ref: str) -> bool:
        """
        删除会话（包括磁盘数据）

        Args:
            session_ref: 会话引用

        Returns:
            是否成功
        """
        session = self.get_session(session_ref)
        if not session:
            return False

        # 移除别名
        if session.alias and session.alias in self._alias_map:
            del self._alias_map[session.alias]

        # 从内存移除
        if session.session_id in self._sessions:
            del self._sessions[session.session_id]

        # 删除磁盘数据
        if session.is_persistent():
            session_dir = self._get_session_dir(session.session_id)
            if os.path.exists(session_dir):
                shutil.rmtree(session_dir)

        if self._current_session == session.session_id:
            self._current_session = None

        logger.info(f"[SessionOutput] 删除会话: {session.session_id}")
        return True

    def list_sessions(self, session_type: Optional[SessionType] = None) -> List[Dict[str, Any]]:
        """
        列出所有会话

        Args:
            session_type: 过滤会话类型，None则列出所有

        Returns:
            会话信息列表
        """
        result = []

        # 列出内存中的会话
        for session in self._sessions.values():
            if session_type is None or session.session_type == session_type:
                result.append({
                    "session_id": session.session_id,
                    "name": session.name,
                    "alias": session.alias,
                    "display_name": session.get_display_name(),
                    "summary": session.summary,
                    "session_type": session.session_type.value,
                    "created_at": session.created_at,
                    "updated_at": session.updated_at,
                    "task_count": len(session.tasks),
                    "is_current": session.session_id == self._current_session,
                })

        # 列出磁盘上的持久化会话（未加载的）
        if os.path.exists(self.sessions_dir):
            for name in os.listdir(self.sessions_dir):
                if name not in self._sessions:
                    session_dir = os.path.join(self.sessions_dir, name)
                    if os.path.isdir(session_dir):
                        meta_file = os.path.join(session_dir, "session.json")
                        if os.path.exists(meta_file):
                            if session_type is None or session_type == SessionType.PERSISTENT:
                                try:
                                    with open(meta_file, "r", encoding="utf-8") as f:
                                        data = json.load(f)
                                    result.append({
                                        "session_id": data["session_id"],
                                        "name": data.get("name", ""),
                                        "alias": data.get("alias"),
                                        "display_name": data.get("alias") or data.get("name") or data["session_id"],
                                        "summary": data.get("summary", ""),
                                        "session_type": data.get("session_type", "persistent"),
                                        "created_at": data.get("created_at", ""),
                                        "updated_at": data.get("updated_at", ""),
                                        "task_count": len(data.get("tasks", {})),
                                        "is_current": False,
                                    })
                                except (json.JSONDecodeError, KeyError):
                                    pass

        # 按更新时间排序
        result.sort(key=lambda x: x["updated_at"], reverse=True)
        return result


# 全局实例
_manager_instance: Optional[SessionOutputManager] = None


def get_session_output_manager(output_root: str = "./output") -> SessionOutputManager:
    """获取全局会话输出管理器"""
    global _manager_instance
    if _manager_instance is None:
        _manager_instance = SessionOutputManager(output_root)
    return _manager_instance


def reset_manager():
    """重置全局管理器（测试用）"""
    global _manager_instance
    _manager_instance = None