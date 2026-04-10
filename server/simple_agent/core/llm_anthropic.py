"""
Anthropic Claude LLM 客户端

使用 Anthropic SDK 调用 Claude 系列模型。
实现与 LLM 类相同的接口，确保无缝替换。

使用方式:
    llm = AnthropicLLM()  # 从环境变量获取配置
    response = llm.chat(messages=[...], tools=[...])

环境变量:
    ANTHROPIC_API_KEY: API 密钥（必需）
    ANTHROPIC_MODEL: 模型名称（默认：claude-sonnet-4-20250514）
    ANTHROPIC_BASE_URL: API 基础 URL（可选）
    ANTHROPIC_TIMEOUT: API 超时时间（秒，默认30）
    ANTHROPIC_MAX_RETRIES: 最大重试次数（默认3）
"""

import json
import os
import time
from typing import Optional

from simple_agent.core.llm import SystemPromptCache


class AnthropicLLM:
    """
    Anthropic Claude LLM 客户端

    实现与 LLM 类相同的接口，使用 Anthropic SDK 调用 Claude。
    自动将 OpenAI 格式消息和工具定义映射为 Anthropic 格式。
    """

    DEFAULT_MODEL = "claude-sonnet-4-20250514"

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None
    ):
        """
        初始化 AnthropicLLM

        Args:
            api_key: API 密钥（默认从 ANTHROPIC_API_KEY 环境变量获取）
            model: 模型名称（默认从 ANTHROPIC_MODEL 环境变量获取，或 claude-sonnet-4-20250514）
            base_url: API 基础 URL（默认从 ANTHROPIC_BASE_URL 环境变量获取）
            timeout: API 超时时间（秒，默认从 ANTHROPIC_TIMEOUT 获取，或 30）
            max_retries: 最大重试次数（默认从 ANTHROPIC_MAX_RETRIES 获取，或 3）
        """
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        self.model = model or os.getenv("ANTHROPIC_MODEL", self.DEFAULT_MODEL)
        self.base_url = base_url or os.getenv("ANTHROPIC_BASE_URL")
        self.timeout = timeout or float(os.getenv("ANTHROPIC_TIMEOUT", "30"))
        self.max_retries = max_retries or int(os.getenv("ANTHROPIC_MAX_RETRIES", "3"))

        if not self.api_key:
            raise ValueError(
                "需要设置 ANTHROPIC_API_KEY 环境变量或传入 api_key 参数"
            )

    def _create_client(self):
        """创建 Anthropic 客户端"""
        from anthropic import Anthropic

        client_kwargs = {
            "api_key": self.api_key,
            "timeout": self.timeout,
            "max_retries": 0,  # 我们自己管理重试
        }
        if self.base_url:
            client_kwargs["base_url"] = self.base_url

        return Anthropic(**client_kwargs)

    def _convert_messages(self, messages: list[dict]) -> tuple[str, list[dict]]:
        """
        将 OpenAI 格式消息列表转换为 Anthropic 格式。

        OpenAI 支持 system role，Anthropic 使用单独的 system 参数。
        返回 (system_prompt, anthropic_messages) 元组。
        """
        system_prompt = ""
        anthropic_messages = []

        for msg in messages:
            role = msg["role"]
            content = msg.get("content", "")

            if role == "system":
                system_prompt = content if isinstance(content, str) else ""
            elif role == "user":
                # 处理多模态内容（如果有）
                if isinstance(content, list):
                    anthropic_content = []
                    for item in content:
                        if item.get("type") == "image_url":
                            # 转换 OpenAI image_url 到 Anthropic image
                            image_url = item["image_url"]["url"]
                            if image_url.startswith("data:"):
                                # base64 内联图片
                                media_type, base64_data = image_url.split(",", 1)
                                media_type = media_type.split(";")[0].split(":", 1)[1]
                                anthropic_content.append({
                                    "type": "image",
                                    "source": {
                                        "type": "base64",
                                        "media_type": media_type,
                                        "data": base64_data,
                                    }
                                })
                            else:
                                anthropic_content.append({
                                    "type": "text",
                                    "text": f"[image_url: {image_url}]"
                                })
                        else:
                            anthropic_content.append(item)
                    anthropic_messages.append({"role": "user", "content": anthropic_content})
                else:
                    anthropic_messages.append({"role": "user", "content": content})
            elif role == "assistant":
                # 处理 assistant 消息中的 tool_calls
                tool_calls = msg.get("tool_calls")
                if tool_calls:
                    content_blocks = []
                    if content:
                        content_blocks.append({"type": "text", "text": content})
                    for tc in tool_calls:
                        content_blocks.append({
                            "type": "tool_use",
                            "id": tc["id"],
                            "name": tc["name"],
                            "input": tc.get("arguments", {}),
                        })
                    anthropic_messages.append({"role": "assistant", "content": content_blocks})
                else:
                    anthropic_messages.append({"role": "assistant", "content": content or ""})
            elif role == "tool":
                # OpenAI tool result 消息 -> Anthropic tool_result
                tool_result = {
                    "type": "tool_result",
                    "tool_use_id": msg.get("tool_call_id", ""),
                    "content": content if isinstance(content, str) else json.dumps(content),
                }
                anthropic_messages.append({"role": "user", "content": [tool_result]})

        return system_prompt, anthropic_messages

    def _convert_tools(self, tools: list[dict]) -> list[dict]:
        """
        将 OpenAI 工具定义转换为 Anthropic 工具定义。

        OpenAI format:
        {
            "type": "function",
            "function": {
                "name": "...",
                "description": "...",
                "parameters": {...}
            }
        }

        Anthropic format:
        {
            "name": "...",
            "description": "...",
            "input_schema": {...}
        }
        """
        anthropic_tools = []
        for tool in tools:
            func = tool.get("function", tool)
            anthropic_tools.append({
                "name": func["name"],
                "description": func.get("description", ""),
                "input_schema": func.get("parameters", {"type": "object", "properties": {}}),
            })
        return anthropic_tools

    def _build_response(self, response) -> dict:
        """
        将 Anthropic 响应转换为标准格式。

        返回与 LLM.chat() 相同的 dict 格式:
        {
            "content": str,
            "tool_calls": list | None,
            "finish_reason": str,
            "model": str
        }
        """
        content_parts = []
        tool_calls = []

        for block in response.content:
            if block.type == "text":
                content_parts.append(block.text)
            elif block.type == "tool_use":
                tool_calls.append({
                    "id": block.id,
                    "name": block.name,
                    "arguments": block.input,
                })

        return {
            "content": "".join(content_parts) if content_parts else "",
            "tool_calls": tool_calls if tool_calls else None,
            "finish_reason": response.stop_reason,
            "model": response.model,
        }

    def _chat_with_retry(self, messages: list, tools: Optional[list] = None, temperature: float = 0.7, max_tokens: Optional[int] = None) -> dict:
        """带重试机制的 LLM 调用"""
        last_error = None

        system_prompt, anthropic_messages = self._convert_messages(messages)
        anthropic_tools = self._convert_tools(tools) if tools else None

        for attempt in range(self.max_retries):
            try:
                client = self._create_client()

                kwargs = {
                    "model": self.model,
                    "messages": anthropic_messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens or 4096,
                }
                if system_prompt:
                    kwargs["system"] = system_prompt
                if anthropic_tools:
                    kwargs["tools"] = anthropic_tools

                response = client.messages.create(**kwargs)
                return self._build_response(response)

            except Exception as e:
                last_error = e
                error_str = str(e).lower()
                if "network" in error_str or "timeout" in error_str or "rate" in error_str:
                    if attempt < self.max_retries - 1:
                        wait_time = min(1.5 ** attempt, 10)
                        time.sleep(wait_time)
                        continue
                break

        raise RuntimeError(f"AnthropicLLM 调用失败（{self.max_retries}次重试）: {last_error}")

    def chat(self, messages: list[dict], tools: Optional[list[dict]] = None, temperature: float = 0.7, max_tokens: Optional[int] = None, stream: bool = False) -> dict:
        """
        调用 Anthropic Claude 聊天接口

        Args:
            messages: 对话历史，格式为 [{"role": "user|assistant|system|tool", "content": "..."}]
            tools: 可用工具列表（OpenAI 工具格式）
            temperature: 温度参数（默认 0.7）
            max_tokens: 最大输出 token 数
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
                return self._chat_streaming(messages, tools, temperature, max_tokens)
            return self._chat_with_retry(messages, tools, temperature, max_tokens)
        except Exception as e:
            raise RuntimeError(f"AnthropicLLM 调用失败: {e}")

    def _chat_streaming(self, messages: list, tools: Optional[list] = None, temperature: float = 0.7, max_tokens: Optional[int] = None) -> dict:
        """流式 LLM 调用 - 收集完整响应"""
        client = self._create_client()

        system_prompt, anthropic_messages = self._convert_messages(messages)
        anthropic_tools = self._convert_tools(tools) if tools else None

        kwargs = {
            "model": self.model,
            "messages": anthropic_messages,
            "temperature": temperature,
            "max_tokens": max_tokens or 4096,
            "stream": True,
        }
        if system_prompt:
            kwargs["system"] = system_prompt
        if anthropic_tools:
            kwargs["tools"] = anthropic_tools

        stream = client.messages.create(**kwargs)

        content_chunks = []
        tool_calls_data = {}
        stop_reason = None

        for event in stream:
            event_type = event.type

            if event_type == "content_block_start":
                block = event.content_block
                if hasattr(block, 'type') and block.type == "tool_use":
                    tool_calls_data[event.index] = {
                        "id": block.id,
                        "name": block.name,
                        "arguments": "",
                    }

            elif event_type == "content_block_delta":
                delta = event.delta
                if hasattr(delta, 'type') and delta.type == "text_delta":
                    content_chunks.append(delta.text)
                elif hasattr(delta, 'type') and delta.type == "input_json_delta":
                    idx = event.index
                    if idx in tool_calls_data:
                        tool_calls_data[idx]["arguments"] += delta.partial_json

            elif event_type == "message_delta":
                if hasattr(event.delta, 'stop_reason') and event.delta.stop_reason:
                    stop_reason = event.delta.stop_reason

        # 组装 tool_calls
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
                    "arguments": args,
                })

        return {
            "content": "".join(content_chunks),
            "tool_calls": tool_calls,
            "finish_reason": stop_reason,
            "model": self.model,
        }

    def chat_stream(self, messages: list[dict], tools: Optional[list[dict]] = None, temperature: float = 0.7, max_tokens: Optional[int] = None):
        """
        流式调用 LLM，生成器模式

        Yields:
            每个 content block delta
        """
        client = self._create_client()

        system_prompt, anthropic_messages = self._convert_messages(messages)
        anthropic_tools = self._convert_tools(tools) if tools else None

        kwargs = {
            "model": self.model,
            "messages": anthropic_messages,
            "temperature": temperature,
            "max_tokens": max_tokens or 4096,
            "stream": True,
        }
        if system_prompt:
            kwargs["system"] = system_prompt
        if anthropic_tools:
            kwargs["tools"] = anthropic_tools

        stream = client.messages.create(**kwargs)

        for event in stream:
            yield event

    def __repr__(self) -> str:
        return f"<AnthropicLLM model={self.model}>"
