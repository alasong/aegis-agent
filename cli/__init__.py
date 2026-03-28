"""
Client Module - CLI 客户端

提供 CLI 与 Server 通信的客户端实现。
"""

from .api_client import ApiClient, ApiClientError, ServerNotAvailableError
from .main import setup_readline_completer, CLI_COMMANDS

__all__ = [
    'ApiClient',
    'ApiClientError',
    'ServerNotAvailableError',
    'setup_readline_completer',
    'CLI_COMMANDS',
]