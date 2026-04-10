"""
记忆系统 - 支持三层记忆和智能压缩

核心改进：
1. LLM语义摘要替代简单分词
2. 工具输出智能压缩
3. 基于重要性动态保留
4. 三层记忆架构（工作/短期/长期）
"""

from typing import Optional, List, Dict, Any
from collections import deque
from dataclasses import dataclass, field
import time
import asyncio
import hashlib
import json


@dataclass
class Experience:
    """经验记录"""
    content: str
    context: str
    result: str
    success: bool
    timestamp: float = field(default_factory=time.time)
    tags: List[str] = field(default_factory=list)
    importance: float = 0.5  # 重要性评分 0-1


class Memory:
    """
    增强记忆系统：三层架构 + 智能压缩

    架构：
    - working_memory: 当前上下文窗口（最近对话）
    - short_term: 短期记忆（重要对话摘要）
    - long_term: 长期记忆（向量存储，可选）
    """

    def __init__(
        self,
        system_prompt: Optional[str] = None,
        window_size: int = 10,
        max_short_term: int = 50,
        vector_store=None,
        llm_client=None
    ):
        """
        初始化记忆系统

        Args:
            system_prompt: 系统提示词
            window_size: 工作记忆窗口大小
            max_short_term: 短期记忆最大容量
            vector_store: 向量存储后端（可选）
            llm_client: LLM客户端（用于生成摘要）
        """
        # 工作记忆（当前上下文）
        self.working_memory: List[Dict] = []
        self._pinned_messages: List[Dict] = []  # 不可压缩消息
        self._window_size = window_size

        # 短期记忆（重要摘要）
        self.short_term: deque = deque(maxlen=max_short_term)
        self._summary: Optional[str] = None

        # 长期记忆（向量存储）
        self.long_term = vector_store
        self._llm_client = llm_client

        # 经验积累
        self.experiences: List[Experience] = []
        self.reflections: List[str] = []

        # 统计
        self._turn_count = 0
        self._importance_threshold = 0.6  # 重要性阈值

        if system_prompt:
            self.add_system(system_prompt)

    # ==================== 基础消息操作 ====================

    def add_system(self, content: str, priority: str = "normal"):
        """添加系统消息"""
        msg = {"role": "system", "content": content, "priority": priority}
        if priority == "high":
            self._pinned_messages.append(msg)
        else:
            self.working_memory.append(msg)

    def add_context(self, content: str):
        """添加上下文消息（不可压缩）"""
        self._pinned_messages.append({
            "role": "system",
            "content": content,
            "priority": "high"
        })

    def add_user(self, content: str):
        """添加用户消息"""
        importance = self._calculate_importance(content)
        self.working_memory.append({
            "role": "user",
            "content": content,
            "importance": importance,
            "timestamp": time.time()
        })
        self._turn_count += 1
        self._check_and_compress()

    def add_assistant(self, content: str, tool_calls: Optional[List] = None):
        """添加助手消息"""
        importance = self._calculate_importance(content)
        msg = {
            "role": "assistant",
            "content": content,
            "importance": importance,
            "timestamp": time.time()
        }
        if tool_calls:
            msg["tool_calls"] = tool_calls
        self.working_memory.append(msg)

    def add_tool_result(self, tool_call_id: str, name: str, content: str):
        """添加工具结果（智能压缩）"""
        # 工具输出压缩
        compressed_content = self._compress_tool_output(name, content)

        self.working_memory.append({
            "role": "tool",
            "tool_call_id": tool_call_id,
            "name": name,
            "content": compressed_content,
            "original_length": len(content),
            "compressed": len(compressed_content) < len(content)
        })

    # ==================== 智能压缩机制 ====================

    def _calculate_importance(self, content: str) -> float:
        """
        计算消息重要性（替代固定窗口）

        基于多维度评估：
        - 长度：过短或过长的重要性较低
        - 关键词：包含决策、结论、问题等关键词的重要性高
        - 结构：包含代码、数据的重要性高
        """
        score = 0.5  # 基础分

        # 长度因素
        length = len(content)
        if 50 < length < 500:
            score += 0.1  # 适中长度
        elif length > 2000:
            score -= 0.1  # 过长

        # 关键词因素
        important_keywords = [
            "决定", "结论", "问题", "关键", "重要", "必须", "需要",
            "错误", "失败", "成功", "完成", "结果"
        ]
        for kw in important_keywords:
            if kw in content:
                score += 0.05

        # 结构因素
        if "```" in content:  # 代码
            score += 0.1
        if any(c.isdigit() for c in content[:50]):  # 数据
            score += 0.05

        return min(1.0, max(0.0, score))

    def _compress_tool_output(self, tool_name: str, content: str) -> str:
        """
        智能压缩工具输出

        策略：
        1. 搜索结果：提取标题和摘要，保留来源链接
        2. 代码输出：保留关键部分
        3. 其他：截断但保留关键信息
        """
        max_length = 1000  # 压缩后最大长度

        if len(content) <= max_length:
            return content

        # 搜索结果压缩
        if "搜索" in tool_name or "search" in tool_name.lower():
            return self._compress_search_result(content, max_length)

        # 代码输出压缩
        if "bash" in tool_name.lower() or "code" in tool_name.lower():
            return self._compress_code_output(content, max_length)

        # 通用压缩：保留前后部分
        return content[:400] + "\n...[已压缩]...\n" + content[-400:]

    def _compress_search_result(self, content: str, max_length: int) -> str:
        """压缩搜索结果：提取关键信息"""
        lines = content.split("\n")
        compressed = []
        total_len = 0

        for line in lines:
            # 保留标题行、URL行、关键数据行
            if any(marker in line for marker in ["#", "http", "来源", "标题", "###"]):
                if total_len + len(line) < max_length:
                    compressed.append(line)
                    total_len += len(line)

            # 保留摘要的前100字符
            elif len(line) > 50 and total_len < max_length - 150:
                snippet = line[:100] + "..." if len(line) > 100 else line
                compressed.append(snippet)
                total_len += len(snippet)

        return "\n".join(compressed) if compressed else content[:max_length]

    def _compress_code_output(self, content: str, max_length: int) -> str:
        """压缩代码输出：保留关键部分"""
        lines = content.split("\n")

        # 保留错误信息、关键输出
        important_lines = []
        other_lines = []

        for line in lines:
            if any(marker in line.lower() for marker in ["error", "错误", "warning", "警告", "success", "成功", "failed", "失败"]):
                important_lines.append(line)
            else:
                other_lines.append(line)

        result = "\n".join(important_lines)
        remaining = max_length - len(result)

        if remaining > 200 and other_lines:
            result += "\n...\n" + "\n".join(other_lines[-5:])  # 保留最后几行

        return result[:max_length]

    def _check_and_compress(self):
        """检查并执行压缩"""
        if len(self.working_memory) <= self._window_size * 2:
            return

        # 按重要性排序，保留重要消息
        important_msgs = [
            m for m in self.working_memory
            if m.get("importance", 0.5) >= self._importance_threshold
            or m.get("role") in ["system", "tool"]
        ]

        # 保留最近的消息
        recent_msgs = self.working_memory[-self._window_size:]

        # 合并去重
        kept_ids = set()
        new_memory = []

        for m in important_msgs + recent_msgs:
            msg_id = id(m)
            if msg_id not in kept_ids:
                kept_ids.add(msg_id)
                new_memory.append(m)

        # 生成被移除消息的摘要
        removed = [m for m in self.working_memory if id(m) not in kept_ids]
        if removed:
            summary = self._generate_summary_sync(removed)
            if summary:
                self.short_term.append({
                    "type": "summary",
                    "content": summary,
                    "timestamp": time.time()
                })

        self.working_memory = new_memory

    def _generate_summary_sync(self, messages: List[Dict]) -> str:
        """
        同步生成摘要（简化版本，用于快速压缩）

        如需LLM摘要，使用 generate_llm_summary 异步方法
        """
        # 提取关键信息
        topics = []
        decisions = []
        questions = []

        for msg in messages:
            content = msg.get("content", "")

            # 提取主题（简化：取前几个词）
            words = content.split()[:5]
            topics.extend([w for w in words if len(w) > 2])

            # 提取决策
            if any(kw in content for kw in ["决定", "选择", "结论"]):
                decisions.append(content[:100])

            # 提取问题
            if "?" in content or "？" in content:
                questions.append(content[:80])

        # 构建摘要
        parts = []
        if topics:
            unique_topics = list(set(topics))[:5]
            parts.append(f"主题: {', '.join(unique_topics)}")
        if decisions:
            parts.append(f"决策: {decisions[0]}...")
        if questions:
            parts.append(f"问题: {questions[0]}...")

        return " | ".join(parts) if parts else ""

    async def generate_llm_summary(self, messages: List[Dict]) -> str:
        """
        使用LLM生成语义摘要

        Args:
            messages: 需要摘要的消息列表

        Returns:
            语义摘要文本
        """
        if not self._llm_client:
            return self._generate_summary_sync(messages)

        # 构建摘要提示
        content_to_summarize = "\n".join([
            f"[{m.get('role')}]: {m.get('content', '')[:200]}"
            for m in messages[:10]  # 限制输入长度
        ])

        summary_prompt = f"""请为以下对话生成简洁的摘要，保留关键决策、结论和问题：

{content_to_summarize}

摘要要求：
1. 保留关键决策和结论
2. 保留未解决的问题
3. 控制在100字以内

摘要："""

        try:
            response = await self._llm_client.chat([
                {"role": "user", "content": summary_prompt}
            ])
            return response.get("content", "")[:200]
        except Exception:
            return self._generate_summary_sync(messages)

    # ==================== 经验积累 ====================

    def add_experience(self, experience: Experience):
        """添加经验记录"""
        self.experiences.append(experience)
        self.short_term.append({
            "type": "experience",
            "content": experience.content,
            "success": experience.success,
            "timestamp": experience.timestamp
        })

    def reflect(self) -> str:
        """生成反思总结"""
        if len(self.experiences) < 3:
            return ""

        successes = [e for e in self.experiences if e.success]
        failures = [e for e in self.experiences if not e.success]

        insights = []
        if successes:
            success_rate = len(successes) / len(self.experiences)
            insights.append(f"成功率: {success_rate:.0%}")

            # 提取成功模式
            success_tags = []
            for e in successes:
                success_tags.extend(e.tags)
            if success_tags:
                from collections import Counter
                common = Counter(success_tags).most_common(3)
                insights.append(f"擅长: {', '.join([t[0] for t in common])}")

        if failures:
            insights.append(f"待改进: {len(failures)}次失败")
            # 分析失败原因
            failure_contexts = [f.context[:50] for f in failures[:2]]
            if failure_contexts:
                insights.append(f"失败场景: {', '.join(failure_contexts)}")

        reflection = " | ".join(insights)
        self.reflections.append(reflection)
        return reflection

    # ==================== 查询接口 ====================

    def get_messages(self) -> List[Dict]:
        """获取所有消息（用于LLM调用）"""
        result = self._pinned_messages.copy()

        # 添加短期记忆摘要
        if self.short_term:
            recent_summaries = [
                item["content"] for item in list(self.short_term)[-3:]
                if item.get("type") == "summary"
            ]
            if recent_summaries:
                result.append({
                    "role": "system",
                    "content": f"[历史摘要] {' | '.join(recent_summaries)}"
                })

        result.extend(self.working_memory)
        return result

    def get_context(self) -> str:
        """获取当前上下文"""
        for msg in self._pinned_messages:
            if msg.get("priority") == "high":
                return msg.get("content", "")
        return ""

    def get_stats(self) -> Dict:
        """获取记忆统计"""
        return {
            "working_memory_size": len(self.working_memory),
            "short_term_size": len(self.short_term),
            "pinned_size": len(self._pinned_messages),
            "turn_count": self._turn_count,
            "experience_count": len(self.experiences),
            "reflection_count": len(self.reflections)
        }

    # ==================== 清理操作 ====================

    def clear(self):
        """清空工作记忆（保留pinned和短期记忆）"""
        self.working_memory.clear()
        self._turn_count = 0

    def clear_all(self):
        """完全清空所有记忆"""
        self.working_memory.clear()
        self._pinned_messages.clear()
        self.short_term.clear()
        self.experiences.clear()
        self.reflections.clear()
        self._turn_count = 0

    def clear_context(self):
        """清理上下文消息"""
        self._pinned_messages.clear()

    # ==================== 向后兼容属性 ====================

    @property
    def messages(self) -> List[Dict]:
        """向后兼容：working_memory 的别名"""
        return self.working_memory

    @messages.setter
    def messages(self, value: List[Dict]):
        """向后兼容：设置 working_memory"""
        self.working_memory = value


# ==================== 向后兼容别名 ====================

# 保持与旧代码的兼容性
EnhancedMemory = Memory