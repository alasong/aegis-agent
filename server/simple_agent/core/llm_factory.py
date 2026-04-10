"""
LLM Factory - 多供应商 LLM 创建

根据 provider 参数返回对应的 LLM 实例，支持动态切换后端。

使用方式:
    from simple_agent.core.llm_factory import create_llm

    # OpenAI (默认)
    llm = create_llm()
    llm = create_llm(provider="openai")

    # Anthropic Claude
    llm = create_llm(provider="anthropic")

    # 带自定义参数
    llm = create_llm(provider="anthropic", model="claude-opus-4-20250514")
"""

from typing import Optional

from simple_agent.core.llm import LLM, OpenAILLM
from simple_agent.core.llm_anthropic import AnthropicLLM

# 已注册的 LLM 供应商
_PROVIDERS = {
    "openai": LLM,
    "anthropic": AnthropicLLM,
}


def register_provider(name: str, llm_class: type):
    """
    注册新的 LLM 供应商。

    Args:
        name: 供应商名称（如 "openai", "anthropic"）
        llm_class: LLM 类（必须实现 chat(messages, tools=None) -> dict 接口）

    Example:
        register_provider("ollama", OllamaLLM)
    """
    _PROVIDERS[name] = llm_class


def list_providers() -> list[str]:
    """返回已注册的 LLM 供应商列表"""
    return list(_PROVIDERS.keys())


def create_llm(
    provider: str = "openai",
    api_key: Optional[str] = None,
    model: Optional[str] = None,
    base_url: Optional[str] = None,
    timeout: Optional[float] = None,
    max_retries: Optional[int] = None,
    **kwargs
):
    """
    创建 LLM 实例。

    Args:
        provider: LLM 供应商名称（"openai" 或 "anthropic"，默认 "openai"）
        api_key: API 密钥
        model: 模型名称
        base_url: API 基础 URL
        timeout: 超时时间（秒）
        max_retries: 最大重试次数
        **kwargs: 传递给具体 LLM 类的额外参数

    Returns:
        LLM 实例（实现 chat(messages, tools=None) -> dict 接口）

    Raises:
        ValueError: 如果 provider 未注册
    """
    if provider not in _PROVIDERS:
        available = ", ".join(sorted(_PROVIDERS.keys()))
        raise ValueError(
            f"未知的 LLM 供应商: {provider!r}，可用的供应商: {available}"
        )

    llm_class = _PROVIDERS[provider]
    return llm_class(
        api_key=api_key,
        model=model,
        base_url=base_url,
        timeout=timeout,
        max_retries=max_retries,
        **kwargs
    )
