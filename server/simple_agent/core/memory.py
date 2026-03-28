"""
记忆系统
"""

from typing import Optional, List
from collections import OrderedDict
import time
import hashlib


class Memory:
    """记忆系统：管理对话历史"""

    def __init__(
        self,
        system_prompt: Optional[str] = None,
        window_size: int = 10,
        summary_threshold: int = 20
    ):
        """
        初始化记忆系统

        Args:
            system_prompt: 系统提示词
            window_size: 滑动窗口大小，保留最近 N 轮对话（默认 10）
            summary_threshold: 触发摘要的阈值（默认 20 轮）
        """
        self.messages: list[dict] = []
        self._pinned_messages: list[dict] = []  # 不可压缩的消息
        self._summary: Optional[str] = None  # 历史摘要

        # 滑动窗口配置
        self._window_size = window_size
        self._summary_threshold = summary_threshold
        self._turn_count = 0  # 对话轮数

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
        self._turn_count += 1
        self._check_and_apply_window()

    def add_assistant(self, content: str, tool_calls: Optional[list] = None):
        """添加助手消息"""
        msg = {"role": "assistant", "content": content}
        if tool_calls:
            msg["tool_calls"] = tool_calls
        self.messages.append(msg)
        # 不增加 turn_count，因为一轮 = user + assistant

    def _check_and_apply_window(self):
        """检查并应用滑动窗口"""
        if self._turn_count <= self._summary_threshold:
            return

        # 获取需要保留的消息（最近 window_size 轮）
        user_messages = [m for m in self.messages if m.get("role") == "user"]
        assistant_messages = [m for m in self.messages if m.get("role") == "assistant"]

        # 保留最近的对话
        keep_user = user_messages[-self._window_size:] if len(user_messages) > self._window_size else user_messages
        keep_assistant = assistant_messages[-self._window_size:] if len(assistant_messages) > self._window_size else assistant_messages

        # 生成摘要（简化版本 - 实际应用中可以用 LLM 生成）
        if len(user_messages) > self._window_size:
            old_messages = user_messages[:-self._window_size] + assistant_messages[:-self._window_size] if len(assistant_messages) > self._window_size else user_messages[:-self._window_size]
            self._summary = self._generate_summary(old_messages)

        # 重建消息列表
        self.messages = []
        for u, a in zip(keep_user, keep_assistant):
            self.messages.append(u)
            self.messages.append(a)

        # 处理不配对的消息
        if len(keep_user) > len(keep_assistant):
            self.messages.append(keep_user[-1])

        self._turn_count = len(keep_user)

    def _generate_summary(self, old_messages: list) -> str:
        """生成历史摘要（简化版本）"""
        topics = set()
        for msg in old_messages:
            content = msg.get("content", "")
            # 提取关键词（简化版本）
            words = content.split()[:10]
            topics.update(words[:3])

        if topics:
            return f"[历史摘要] 讨论过的话题: {', '.join(list(topics)[:5])}"
        return "[历史摘要] 之前的对话内容已压缩"
    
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
        获取所有消息（pinned + summary + normal）

        Pinned 消息（上下文）始终在最前面
        """
        result = self._pinned_messages.copy()

        # 如果有历史摘要，插入到 normal 消息之前
        if self._summary:
            result.append({"role": "system", "content": self._summary})

        result.extend(self.messages)
        return result

    def get_summary(self) -> Optional[str]:
        """获取历史摘要"""
        return self._summary

    def get_turn_count(self) -> int:
        """获取当前对话轮数"""
        return self._turn_count

    def get_window_stats(self) -> dict:
        """获取滑动窗口统计信息"""
        return {
            "turn_count": self._turn_count,
            "window_size": self._window_size,
            "summary_threshold": self._summary_threshold,
            "message_count": len(self.messages),
            "has_summary": self._summary is not None
        }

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
