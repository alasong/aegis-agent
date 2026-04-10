"""
LLM - OpenAI 兼容的 LLM 客户端

支持任何 OpenAI 兼容的 API：
- OpenAI (GPT-4, GPT-3.5)
- Azure OpenAI
- 本地部署 (vLLM, Ollama 等)
- 其他兼容服务

使用方式:
    llm = LLM()  # 从环境变量获取配置
    response = llm.chat(messages=[...], tools=[...])

环境变量:
    OPENAI_API_KEY: API 密钥（必需）
    OPENAI_MODEL: 模型名称（默认：gpt-4o-mini）
    OPENAI_BASE_URL: API 基础 URL（可选）
    OPENAI_TIMEOUT: API 超时时间（秒，默认30）
    OPENAI_MAX_RETRIES: 最大重试次数（默认3）
"""

import json
import os
import time
import hashlib
from typing import Optional
from collections import OrderedDict


class SystemPromptCache:
    """
    System Prompt 缓存

    特性：
    - Hash-based 缓存键
    - TTL 过期策略
    - LRU 淘汰策略
    - 缓存命中/未命中统计
    """

    def __init__(self, max_size: int = 100, ttl_seconds: int = 3600):
        """
        初始化缓存

        Args:
            max_size: 最大缓存条目数
            ttl_seconds: 缓存过期时间（秒）
        """
        self._cache: OrderedDict = OrderedDict()
        self._max_size = max_size
        self._ttl = ttl_seconds
        self._stats = {
            "hits": 0,
            "misses": 0,
            "evictions": 0
        }

    def _hash_prompt(self, prompt: str) -> str:
        """生成 prompt 的 hash 键"""
        return hashlib.sha256(prompt.encode()).hexdigest()[:16]

    def get(self, prompt: str) -> Optional[dict]:
        """
        从缓存获取 prompt 信息

        Returns:
            {"hash": str, "cached": True} 如果命中
            None 如果未命中
        """
        key = self._hash_prompt(prompt)

        if key in self._cache:
            entry = self._cache[key]

            # 检查 TTL
            if time.time() - entry["timestamp"] > self._ttl:
                del self._cache[key]
                self._stats["misses"] += 1
                return None

            # LRU：移动到末尾
            self._cache.move_to_end(key)
            self._stats["hits"] += 1

            return {
                "hash": key,
                "cached": True,
                "created_at": entry["timestamp"]
            }

        self._stats["misses"] += 1
        return None

    def set(self, prompt: str, metadata: Optional[dict] = None) -> str:
        """
        将 prompt 添加到缓存

        Returns:
            缓存键（hash）
        """
        key = self._hash_prompt(prompt)

        # LRU 淘汰
        if len(self._cache) >= self._max_size:
            self._cache.popitem(last=False)
            self._stats["evictions"] += 1

        self._cache[key] = {
            "prompt": prompt[:100] + "..." if len(prompt) > 100 else prompt,
            "timestamp": time.time(),
            "metadata": metadata or {}
        }

        return key

    def warm_up(self, prompts: dict[str, str]):
        """
        预热缓存

        Args:
            prompts: {name: prompt_content} 字典
        """
        for name, prompt in prompts.items():
            self.set(prompt, {"name": name})

    def get_stats(self) -> dict:
        """获取缓存统计信息"""
        total = self._stats["hits"] + self._stats["misses"]
        hit_rate = self._stats["hits"] / total if total > 0 else 0

        return {
            **self._stats,
            "size": len(self._cache),
            "max_size": self._max_size,
            "hit_rate": round(hit_rate, 4),
            "ttl_seconds": self._ttl
        }

    def clear(self):
        """清空缓存"""
        self._cache.clear()


# 全局 System Prompt 缓存实例
_system_prompt_cache = SystemPromptCache()


def get_system_prompt_cache() -> SystemPromptCache:
    """获取全局 System Prompt 缓存"""
    return _system_prompt_cache


class LLM:
    """
    OpenAI 兼容的 LLM 客户端

    调用 OpenAI 或兼容 API 提供聊天和工具调用能力
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None
    ):
        """
        初始化 LLM

        Args:
            api_key: API 密钥（默认从 OPENAI_API_KEY 环境变量获取）
            model: 模型名称（默认从 OPENAI_MODEL 环境变量获取，或 gpt-4o-mini）
            base_url: API 基础 URL（默认从 OPENAI_BASE_URL 环境变量获取）
            timeout: API 超时时间（秒，默认从 OPENAI_TIMEOUT 获取，或 30）
            max_retries: 最大重试次数（默认从 OPENAI_MAX_RETRIES 获取，或 3）
        """
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.model = model or os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        self.base_url = base_url or os.getenv("OPENAI_BASE_URL")
        self.timeout = timeout or float(os.getenv("OPENAI_TIMEOUT", "30"))
        self.max_retries = max_retries or int(os.getenv("OPENAI_MAX_RETRIES", "3"))

        if not self.api_key:
            raise ValueError("需要设置 OPENAI_API_KEY 环境变量或传入 api_key 参数")

    def _create_client(self):
        """创建 OpenAI 客户端（带超时设置）"""
        from openai import OpenAI
        return OpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
            timeout=self.timeout
        )

    def _chat_with_retry(self, messages: list, tools: Optional[list] = None) -> dict:
        """带重试机制的 LLM 调用"""
        last_error = None

        for attempt in range(self.max_retries):
            try:
                client = self._create_client()

                kwargs = {
                    "model": self.model,
                    "messages": messages
                }
                if tools:
                    kwargs["tools"] = tools

                response = client.chat.completions.create(**kwargs)

                message = response.choices[0].message

                tool_calls = None
                if message.tool_calls:
                    tool_calls = [
                        {
                            "id": tc.id,
                            "name": tc.function.name,
                            "arguments": json.loads(tc.function.arguments)
                        }
                        for tc in message.tool_calls
                    ]

                return {
                    "content": message.content or "",
                    "tool_calls": tool_calls,
                    "finish_reason": response.choices[0].finish_reason,
                    "model": response.model
                }

            except Exception as e:
                last_error = e
                # 网络错误或 rate limit 错误才重试
                error_str = str(e).lower()
                if "network" in error_str or "timeout" in error_str or "rate" in error_str:
                    if attempt < self.max_retries - 1:
                        # 指数退避
                        wait_time = min(1.5 ** attempt, 10)
                        time.sleep(wait_time)
                        continue
                # 非网络错误不重试
                break

        raise RuntimeError(f"LLM 调用失败（{self.max_retries}次重试）: {last_error}")

    def chat(self, messages: list[dict], tools: Optional[list[dict]] = None, stream: bool = False) -> dict:
        """
        调用 LLM 聊天接口

        Args:
            messages: 对话历史，格式为 [{"role": "user|assistant|system", "content": "..."}]
            tools: 可用工具列表（OpenAI 工具格式）
            stream: 是否使用流式输出

        Returns:
            {
                "content": str,           # 回复内容
                "tool_calls": list | None, # 工具调用列表
                "finish_reason": str       # 结束原因
            }
        """
        try:
            if stream:
                return self._chat_streaming(messages, tools)
            return self._chat_with_retry(messages, tools)
        except Exception as e:
            raise RuntimeError(f"LLM 调用失败: {e}")

    def _chat_streaming(self, messages: list, tools: Optional[list] = None) -> dict:
        """流式 LLM 调用 - 收集完整响应"""
        client = self._create_client()

        kwargs = {
            "model": self.model,
            "messages": messages,
            "stream": True
        }
        if tools:
            kwargs["tools"] = tools

        stream = client.chat.completions.create(**kwargs)

        content_chunks = []
        tool_calls_data = {}
        finish_reason = None

        for chunk in stream:
            delta = chunk.choices[0].delta

            if delta.content:
                content_chunks.append(delta.content)

            if delta.tool_calls:
                for tc in delta.tool_calls:
                    idx = tc.index
                    if idx not in tool_calls_data:
                        tool_calls_data[idx] = {
                            "id": tc.id or "",
                            "name": "",
                            "arguments": ""
                        }
                    if tc.function:
                        if tc.function.name:
                            tool_calls_data[idx]["name"] = tc.function.name
                        if tc.function.arguments:
                            tool_calls_data[idx]["arguments"] += tc.function.arguments

            if chunk.choices[0].finish_reason:
                finish_reason = chunk.choices[0].finish_reason

        # 组装结果
        tool_calls = None
        if tool_calls_data:
            tool_calls = []
            for idx in sorted(tool_calls_data.keys()):
                tc_data = tool_calls_data[idx]
                try:
                    args = json.loads(tc_data["arguments"]) if tc_data["arguments"] else {}
                except json.JSONDecodeError:
                    args = {}
                tool_calls.append({
                    "id": tc_data["id"],
                    "name": tc_data["name"],
                    "arguments": args
                })

        return {
            "content": "".join(content_chunks),
            "tool_calls": tool_calls,
            "finish_reason": finish_reason,
            "model": self.model
        }

    def chat_stream(self, messages: list[dict], tools: Optional[list[dict]] = None):
        """
        流式调用 LLM，生成器模式

        Yields:
            每个 token 或 tool_call delta
        """
        client = self._create_client()

        kwargs = {
            "model": self.model,
            "messages": messages,
            "stream": True
        }
        if tools:
            kwargs["tools"] = tools

        stream = client.chat.completions.create(**kwargs)

        for chunk in stream:
            yield chunk

    def __repr__(self) -> str:
        return f"<LLM model={self.model}>"


# 向后兼容别名
OpenAILLM = LLM
LLMInterface = LLM  # 保持接口兼容
