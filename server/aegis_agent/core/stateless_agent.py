"""
无状态 Agent 基座 - 支持横向上下文切换

DEPRECATED: This module is preserved for backward compatibility.
New code should use Agent with ContextSpace (aegis_agent.core.context_space)
or LayeredAgent (aegis_agent.core.layered_agent) instead.

设计理念：
- Agent 基座不动，切换上下文即可改变 Agent 身份
- 同一 Session 内多 Agent 协作
- 灵活的记忆共享/隔离
- 资源效率高（复用 LLM 连接、工具实例）

Recommended alternatives:
  - For complexity-based routing: use LayeredAgent
  - For context switching: use AgentContext from context_space
  - For general use: use the base Agent class
"""

import warnings
from typing import Optional, Dict, Any, List
from aegis_agent.core.context_space import (
    AgentContext,
    AgentConfig,
    AgentContextFactory,
    SessionContext,
    MemoryMode,
)


class StatelessAgent:
    """
    无状态 Agent 基座

    核心特性：
    1. 上下文切换 = Agent 身份切换
    2. 资源复用（LLM 连接、工具实例）
    3. 灵活的记忆管理

    使用方式：
    ```python
    agent = StatelessAgent()
    agent.switch_context(AgentContextFactory.create("developer", session))
    result = agent.run("实现一个排序算法")
    ```
    """

    def __init__(self):
        """初始化无状态基座"""
        warnings.warn(
            "StatelessAgent is deprecated. Use Agent with ContextSpace or LayeredAgent instead.",
            DeprecationWarning,
            stacklevel=2
        )
        self._context: Optional[AgentContext] = None
        self._llm: Optional[Any] = None
        self._tool_registry: Optional[Any] = None
        self._state: Dict[str, Any] = {}

    @property
    def context(self) -> Optional[AgentContext]:
        """当前 Agent 上下文"""
        return self._context

    @property
    def agent_type(self) -> Optional[str]:
        """当前 Agent 类型"""
        if self._context:
            return self._context.agent_type
        return None

    def switch_context(self, context: AgentContext):
        """
        切换上下文 = 切换 Agent 身份

        Args:
            context: 新的 Agent 上下文

        Raises:
            ValueError: 上下文无效
        """
        # 验证上下文
        self._validate_context(context)

        # 清理临时状态
        self._cleanup_state()

        # 切换上下文
        self._context = context

        # 加载配置
        self._load_config()

    def _validate_context(self, context: AgentContext):
        """验证上下文有效性"""
        if not isinstance(context, AgentContext):
            raise ValueError("context 必须是 AgentContext 类型")

        if not context.system_prompt:
            raise ValueError("AgentContext 必须有 system_prompt")

    def _cleanup_state(self):
        """清理临时状态"""
        self._state.clear()
        # 注意：不清理 LLM 连接，复用
        # 注意：不清理工具实例，复用

    def _load_config(self):
        """从上下文加载配置"""
        # 加载工具配置（延迟初始化）
        # 实际工具实例在 run() 时初始化
        pass

    def get_memory(self) -> List[Dict[str, Any]]:
        """
        获取当前记忆

        根据上下文的 memory_mode 返回相应记忆
        """
        if not self._context:
            return []
        return self._context.get_memory()

    def add_memory(self, message: Dict[str, Any]):
        """
        添加记忆

        根据上下文的 memory_mode 写入相应位置
        """
        if self._context:
            self._context.add_memory(message)

    def get_system_prompt(self) -> Optional[str]:
        """获取当前系统提示词"""
        if self._context:
            return self._context.system_prompt
        return None

    def get_tools(self) -> List[str]:
        """获取当前可用工具列表"""
        if self._context:
            return self._context.tools
        return []

    def get_max_iterations(self) -> int:
        """获取最大迭代次数"""
        if self._context:
            return self._context.get("max_iterations", 10)
        return 10

    def get_llm_config(self) -> Dict[str, Any]:
        """获取 LLM 配置"""
        if self._context:
            return self._context.get("llm_config", {})
        return {}

    def set_state(self, key: str, value: Any):
        """设置临时状态"""
        self._state[key] = value

    def get_state(self, key: str, default: Any = None) -> Any:
        """获取临时状态"""
        return self._state.get(key, default)

    def clear_state(self):
        """清空临时状态"""
        self._state.clear()

    def clear_context(self):
        """
        清空上下文（用于 Agent 池回收）

        将 Agent 恢复到无上下文状态，准备下次复用
        """
        self._context = None
        self._state.clear()
        # 注意：保留 _llm 和 _tool_registry，复用资源

    def has_context(self) -> bool:
        """是否已设置上下文"""
        return self._context is not None

    def get_context_info(self) -> Dict[str, Any]:
        """获取当前上下文信息"""
        if not self._context:
            return {"has_context": False}

        return {
            "has_context": True,
            "agent_type": self._context.agent_type,
            "memory_mode": self._context.memory_mode.value,
            "tools": self._context.tools,
            "max_iterations": self._context.get("max_iterations", 10),
            "isolated_memory_count": self._context.get_isolated_memory_count(),
        }

    def __repr__(self) -> str:
        if self._context:
            return f"StatelessAgent(type={self._context.agent_type}, memory_mode={self._context.memory_mode.value})"
        return "StatelessAgent(no_context)"


class StatelessAgentManager:
    """
    无状态 Agent 管理器

    管理 Session 与 StatelessAgent 的绑定
    """

    def __init__(self):
        self._agents: Dict[str, StatelessAgent] = {}  # session_id -> agent

    def get_or_create(self, session_id: str) -> StatelessAgent:
        """获取或创建 Session 的 Agent"""
        if session_id not in self._agents:
            self._agents[session_id] = StatelessAgent()
        return self._agents[session_id]

    def switch_agent_type(
        self,
        session_id: str,
        agent_type: str,
        session_context: Optional[SessionContext] = None
    ) -> StatelessAgent:
        """
        切换 Session 的 Agent 类型

        Args:
            session_id: 会话 ID
            agent_type: 目标 Agent 类型
            session_context: 会话上下文（作为 AgentContext 的 parent）

        Returns:
            切换后的 StatelessAgent
        """
        agent = self.get_or_create(session_id)
        context = AgentContextFactory.create(agent_type, session_context)
        agent.switch_context(context)
        return agent

    def remove(self, session_id: str):
        """移除 Session 的 Agent"""
        if session_id in self._agents:
            del self._agents[session_id]

    def list_sessions(self) -> List[str]:
        """列出所有 Session"""
        return list(self._agents.keys())

    def get_agent_info(self, session_id: str) -> Optional[Dict[str, Any]]:
        """获取 Session Agent 信息"""
        agent = self._agents.get(session_id)
        if agent:
            return agent.get_context_info()
        return None