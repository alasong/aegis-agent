"""
记忆系统
"""

from typing import Optional


class Memory:
    """记忆系统：管理对话历史"""

    def __init__(self, system_prompt: Optional[str] = None):
        self.messages: list[dict] = []
        self._pinned_messages: list[dict] = []  # 不可压缩的消息
        if system_prompt:
            self.add_system(system_prompt)

    def add_system(self, content: str, priority: str = "normal"):
        """
        添加系统消息

        Args:
            content: 消息内容
            priority: 优先级 - "high" 表示不可压缩，"normal" 表示可压缩
        """
        msg = {"role": "system", "content": content}
        if priority == "high":
            self._pinned_messages.append(msg)
        else:
            self.messages.append(msg)

    def add_context(self, content: str):
        """
        添加上下文消息（不可压缩，高优先级）

        用于注入时间、位置等 Session 级别上下文
        """
        self._pinned_messages.append({
            "role": "system",
            "content": content,
            "priority": "high"
        })
    
    def add_user(self, content: str):
        """添加用户消息"""
        self.messages.append({"role": "user", "content": content})
    
    def add_assistant(self, content: str, tool_calls: Optional[list] = None):
        """添加助手消息"""
        msg = {"role": "assistant", "content": content}
        if tool_calls:
            msg["tool_calls"] = tool_calls
        self.messages.append(msg)
    
    def add_tool_result(self, tool_call_id: str, name: str, content: str):
        """添加工具执行结果"""
        self.messages.append({
            "role": "tool",
            "tool_call_id": tool_call_id,
            "name": name,
            "content": content
        })
    
    def get_messages(self) -> list[dict]:
        """
        获取所有消息（pinned + normal）

        Pinned 消息（上下文）始终在最前面
        """
        return self._pinned_messages + self.messages

    def clear(self):
        """清空记忆（保留 pinned 消息）"""
        self.messages.clear()

    def clear_all(self):
        """完全清空记忆（包括 pinned 消息）"""
        self.messages.clear()
        self._pinned_messages.clear()

    def get_context(self) -> str:
        """获取当前上下文信息"""
        for msg in self._pinned_messages:
            if msg.get("priority") == "high":
                return msg.get("content", "")
        return ""

    def has_context(self) -> bool:
        """检查是否有上下文注入"""
        return len(self._pinned_messages) > 0

    def clear_context(self):
        """清理上下文消息（用于更新实时时间等）"""
        self._pinned_messages.clear()
