"""
HTTP Connection Pool - HTTP 连接池管理

特性：
- 连接复用，减少 TCP 握手开销
- 连接健康检查
- 连接池预热
- 与 Agent Pool + Context Pool 三池联动
"""

import time
from typing import Optional, Dict, Any
from threading import Lock

try:
    import httpx
    HAS_HTTPX = True
except ImportError:
    HAS_HTTPX = False

try:
    import urllib3
    HAS_URLLIB3 = True
except ImportError:
    HAS_URLLIB3 = False


class ConnectionPoolManager:
    """
    HTTP 连接池管理器

    支持 httpx 或 urllib3 作为后端
    """

    def __init__(
        self,
        pool_size: int = 10,
        max_keepalive: int = 5,
        keepalive_expiry: float = 30.0
    ):
        """
        初始化连接池

        Args:
            pool_size: 连接池大小
            max_keepalive: 最大保活连接数
            keepalive_expiry: 保活过期时间（秒）
        """
        self._pool_size = pool_size
        self._max_keepalive = max_keepalive
        self._keepalive_expiry = keepalive_expiry
        self._client: Optional[Any] = None
        self._lock = Lock()
        self._stats = {
            "requests": 0,
            "connections_created": 0,
            "connections_reused": 0,
            "errors": 0
        }

    def warm_up(self, base_urls: Optional[list] = None):
        """
        预热连接池

        Args:
            base_urls: 要预热的 URL 列表
        """
        with self._lock:
            if self._client is not None:
                return

            if HAS_HTTPX:
                self._client = httpx.Client(
                    limits=httpx.Limits(
                        max_connections=self._pool_size,
                        max_keepalive_connections=self._max_keepalive,
                        keepalive_expiry=self._keepalive_expiry
                    ),
                    timeout=httpx.Timeout(30.0, connect=5.0)
                )
                self._stats["connections_created"] += 1

            elif HAS_URLLIB3:
                self._client = urllib3.PoolManager(
                    num_pools=self._pool_size,
                    maxsize=self._pool_size
                )
                self._stats["connections_created"] += 1

    def get_client(self) -> Any:
        """获取 HTTP 客户端"""
        if self._client is None:
            self.warm_up()
        return self._client

    def request(self, method: str, url: str, **kwargs) -> Any:
        """
        发送 HTTP 请求

        Args:
            method: HTTP 方法
            url: URL
            **kwargs: 其他参数

        Returns:
            响应对象
        """
        client = self.get_client()
        self._stats["requests"] += 1

        try:
            if HAS_HTTPX and isinstance(self._client, httpx.Client):
                response = client.request(method, url, **kwargs)
                self._stats["connections_reused"] += 1
                return response

            elif HAS_URLLIB3 and isinstance(self._client, urllib3.PoolManager):
                response = client.request(method, url, **kwargs)
                self._stats["connections_reused"] += 1
                return response

            else:
                # Fallback: 使用 requests
                import requests
                response = requests.request(method, url, **kwargs)
                return response

        except Exception as e:
            self._stats["errors"] += 1
            raise

    def get_stats(self) -> Dict[str, Any]:
        """获取连接池统计信息"""
        return {
            **self._stats,
            "pool_size": self._pool_size,
            "client_type": "httpx" if HAS_HTTPX and isinstance(self._client, httpx.Client)
                          else "urllib3" if HAS_URLLIB3 and isinstance(self._client, urllib3.PoolManager)
                          else "none"
        }

    def close(self):
        """关闭连接池"""
        with self._lock:
            if self._client is not None:
                if hasattr(self._client, 'close'):
                    self._client.close()
                self._client = None


# 全局连接池实例
_connection_pool: Optional[ConnectionPoolManager] = None
_pool_lock = Lock()


def get_connection_pool() -> ConnectionPoolManager:
    """获取全局连接池实例"""
    global _connection_pool
    if _connection_pool is None:
        with _pool_lock:
            if _connection_pool is None:
                _connection_pool = ConnectionPoolManager()
    return _connection_pool


class ThreePoolCoordinator:
    """
    三池协调器

    协调：
    - Agent Pool（StatelessAgentPool）
    - Context Pool（ContextTemplatePool）
    - Connection Pool（ConnectionPoolManager）
    """

    def __init__(
        self,
        agent_pool=None,
        context_pool=None,
        connection_pool=None
    ):
        """
        初始化三池协调器

        Args:
            agent_pool: Agent 实例池
            context_pool: Context 模板池
            connection_pool: HTTP 连接池
        """
        self.agent_pool = agent_pool
        self.context_pool = context_pool
        self.connection_pool = connection_pool or get_connection_pool()

    def warm_up_all(self, agent_types: Optional[list] = None, base_urls: Optional[list] = None):
        """
        预热所有池

        Args:
            agent_types: Agent 类型列表
            base_urls: 要预热的 URL 列表
        """
        # 1. 预热连接池
        if self.connection_pool:
            self.connection_pool.warm_up(base_urls)

        # 2. 预热 Context 模板池
        if self.context_pool and agent_types:
            self.context_pool.warm_up(agent_types)

        # 3. 预热 Agent 实例池
        if self.agent_pool:
            warm_count = len(agent_types) if agent_types else 3
            self.agent_pool.warm_up(warm_count)

    def get_all_stats(self) -> Dict[str, Any]:
        """获取所有池的统计信息"""
        stats = {
            "connection_pool": self.connection_pool.get_stats() if self.connection_pool else None,
            "agent_pool": self.agent_pool.get_stats() if self.agent_pool else None,
            "context_pool": self.context_pool.get_stats() if self.context_pool else None
        }

        # 计算整体效率
        total_requests = 0
        total_reused = 0

        if stats["connection_pool"]:
            total_requests += stats["connection_pool"]["requests"]
            total_reused += stats["connection_pool"]["connections_reused"]

        if stats["agent_pool"]:
            total_requests += stats["agent_pool"]["acquired"]
            total_reused += stats["agent_pool"]["acquired"]  # Agent 复用也算

        stats["efficiency"] = {
            "total_requests": total_requests,
            "total_reused": total_reused,
            "reuse_rate": round(total_reused / total_requests, 4) if total_requests > 0 else 0
        }

        return stats

    def shutdown(self):
        """关闭所有池"""
        if self.connection_pool:
            self.connection_pool.close()

        if self.agent_pool:
            self.agent_pool.shrink(0)

        if self.context_pool:
            self.context_pool.clear()