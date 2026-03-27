"""
统一配置模块

集中管理所有超时、重试、URL 等配置，替换分散的硬编码值。

Usage:
    from simple_agent.config import TimeoutConfig, APIConfig, RetryConfig

    timeout = TimeoutConfig.HTTP_REQUEST  # 30
    retries = RetryConfig.MAX_RETRIES     # 3
"""

import os
from dataclasses import dataclass, field
from typing import Dict, List, Optional


# ==================== 超时配置 ====================

@dataclass(frozen=True)
class TimeoutConfig:
    """超时配置（单位：秒）"""

    # HTTP 请求超时
    HTTP_REQUEST: int = 30
    HTTP_CONNECT: int = 10

    # Web 搜索超时
    WEB_SEARCH_DEFAULT: int = 10
    WEB_SEARCH_EXTENDED: int = 15
    WEB_SEARCH_SHORT: int = 5

    # 工具执行超时
    TOOL_DEFAULT: int = 300       # 5 分钟
    TOOL_MAX: int = 600           # 10 分钟
    TOOL_BASH: int = 300

    # Agent 执行超时
    AGENT_DEFAULT: int = 60
    AGENT_ORPHAN_TIMEOUT: int = 3600  # 1 小时

    # 沙箱超时
    SANDBOX_DEFAULT: int = 30

    # 队列操作超时
    QUEUE_GET: float = 1.0
    THREAD_JOIN: int = 5

    # 工作流超时
    WORKFLOW_DEFAULT: float = 300.0

    @classmethod
    def from_env(cls) -> "TimeoutConfig":
        """从环境变量加载配置"""
        return cls(
            HTTP_REQUEST=int(os.getenv("TIMEOUT_HTTP_REQUEST", 30)),
            HTTP_CONNECT=int(os.getenv("TIMEOUT_HTTP_CONNECT", 10)),
            TOOL_DEFAULT=int(os.getenv("TIMEOUT_TOOL_DEFAULT", 300)),
        )


# ==================== API 配置 ====================

@dataclass
class APIConfig:
    """API 端点配置"""

    # 搜索引擎 API
    SEARCH_ENGINES: Dict[str, str] = field(default_factory=lambda: {
        "duckduckgo": "https://api.duckduckgo.com/",
        "serper": "https://google.serper.dev/search",
        "serpapi": "https://serpapi.com/search",
        "google": "https://www.googleapis.com/customsearch/v1",
    })

    # 默认搜索引擎
    DEFAULT_SEARCH_ENGINE: str = "duckduckgo"

    # API 基础 URL
    LLM_API_BASE: str = "https://api.openai.com/v1"

    @classmethod
    def get_search_url(cls, engine: str) -> Optional[str]:
        """获取搜索引擎 URL"""
        instance = cls()
        return instance.SEARCH_ENGINES.get(engine)


# ==================== 重试配置 ====================

@dataclass(frozen=True)
class RetryConfig:
    """重试配置"""

    MAX_RETRIES: int = 3
    RETRY_DELAY: float = 1.0          # 秒
    RETRY_BACKOFF: float = 2.0        # 指数退避因子

    # HTTP 重试
    HTTP_MAX_RETRIES: int = 3
    HTTP_RETRY_STATUS_CODES: List[int] = field(
        default_factory=lambda: [429, 500, 502, 503, 504]
    )


# ==================== 并发配置 ====================

@dataclass(frozen=True)
class ConcurrencyConfig:
    """并发控制配置"""

    MAX_CONCURRENT_REQUESTS: int = 5
    MAX_CONCURRENT_AGENTS: int = 5
    MAX_WORKFLOW_TASKS: int = 10


# ==================== Agent 配置 ====================

@dataclass(frozen=True)
class AgentConfig:
    """Agent 默认配置"""

    MAX_ITERATIONS: int = 50
    MAX_RECOVERY_ATTEMPTS: int = 3
    DEFAULT_VERBOSE: bool = True

    # 记忆压缩阈值
    MEMORY_COMPACT_THRESHOLD: int = 100


# ==================== 沙箱配置 ====================

@dataclass
class SandboxConfig:
    """沙箱安全配置"""

    # 允许的目录
    ALLOWED_DIRS: List[str] = field(default_factory=lambda: ["/tmp"])

    # 危险命令模式
    DANGEROUS_PATTERNS: List[str] = field(default_factory=lambda: [
        r"rm\s+-rf\s+/",
        r"sudo\s+",
        r"chmod\s+777",
        r">\s*/dev/",
        r"mkfs",
        r"dd\s+if=",
        r"curl.*\|\s*bash",
        r"wget.*\|\s*bash",
    ])

    # 受保护文件
    PROTECTED_FILES: List[str] = field(default_factory=lambda: [
        ".env",
        "credentials.json",
        "*.key",
        "*.pem",
    ])


# ==================== 全局实例 ====================

# 单例实例（可通过 set_*_config 覆盖）
_timeout_config: TimeoutConfig = TimeoutConfig()
_api_config: APIConfig = APIConfig()
_retry_config: RetryConfig = RetryConfig()
_concurrency_config: ConcurrencyConfig = ConcurrencyConfig()
_agent_config: AgentConfig = AgentConfig()
_sandbox_config: SandboxConfig = SandboxConfig()


def get_timeout_config() -> TimeoutConfig:
    """获取超时配置"""
    return _timeout_config


def get_api_config() -> APIConfig:
    """获取 API 配置"""
    return _api_config


def get_retry_config() -> RetryConfig:
    """获取重试配置"""
    return _retry_config


def get_concurrency_config() -> ConcurrencyConfig:
    """获取并发配置"""
    return _concurrency_config


def get_agent_config() -> AgentConfig:
    """获取 Agent 配置"""
    return _agent_config


def get_sandbox_config() -> SandboxConfig:
    """获取沙箱配置"""
    return _sandbox_config


# ==================== 配置覆盖 ====================

def set_timeout_config(config: TimeoutConfig) -> None:
    """设置超时配置（用于测试或自定义）"""
    global _timeout_config
    _timeout_config = config


def set_api_config(config: APIConfig) -> None:
    """设置 API 配置"""
    global _api_config
    _api_config = config


def set_agent_config(config: AgentConfig) -> None:
    """设置 Agent 配置"""
    global _agent_config
    _agent_config = config


# ==================== 便捷常量 ====================

# 向后兼容的常量导出
DEFAULT_TIMEOUT = TimeoutConfig.TOOL_DEFAULT
MAX_TIMEOUT = TimeoutConfig.TOOL_MAX
REQUEST_TIMEOUT = TimeoutConfig.HTTP_REQUEST
MAX_RETRIES = RetryConfig.MAX_RETRIES
MAX_ITERATIONS = AgentConfig.MAX_ITERATIONS