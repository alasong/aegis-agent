"""
Recovery Strategies - Strategy enums and strategy classes
"""

import time
import threading
from typing import Optional, Dict, Any, List, Callable, Tuple
from dataclasses import dataclass, field
from collections import defaultdict
from datetime import datetime
from enum import Enum


# ==================== Enums and Data Models ====================


class RecoveryStrategy(Enum):
    """恢复策略"""

    RETRY = "retry"  # 重试
    REGENERATE_AGENT = "regenerate"  # 重新生成 Agent
    SWITCH_AGENT = "switch"  # 切换 Agent
    DECOMPOSE_TASK = "decompose"  # 分解任务
    SKIP_STEP = "skip"  # 跳过当前步骤
    ROLLBACK = "rollback"  # 回滚到上一个稳定状态


@dataclass
class RecoveryResult:
    """恢复结果"""

    success: bool
    strategy: RecoveryStrategy
    new_agent: Optional[Any] = None
    result: Optional[str] = None
    error_message: Optional[str] = None
    attempts: int = 0
    execution_time: float = 0.0

    def to_dict(self) -> dict:
        return {
            "success": self.success,
            "strategy": self.strategy.value,
            "new_agent": self.new_agent.name if self.new_agent else None,
            "result": self.result,
            "error_message": self.error_message,
            "attempts": self.attempts,
            "execution_time": round(self.execution_time, 2),
        }


# ==================== Circuit Breaker ====================


class CircuitState(Enum):
    """熔断器状态"""

    CLOSED = "closed"  # 正常：允许调用
    OPEN = "open"  # 熔断：阻止调用
    HALF_OPEN = "half_open"  # 半开：测试恢复


@dataclass
class CircuitBreakerConfig:
    """熔断器配置"""

    failure_threshold: int = 3  # 失败阈值
    success_threshold: int = 2  # 成功阈值（半开状态）
    timeout_seconds: float = 60.0  # 熔断超时（秒）
    excluded_errors: List[str] = field(default_factory=lambda: ["persistence"])


class CircuitBreaker:
    """
    熔断器 - 避免重复调用失败的工具

    状态转换:
    CLOSED --失败 N 次--> OPEN --超时--> HALF_OPEN --成功 M 次--> CLOSED
    """

    def __init__(self, config: Optional[CircuitBreakerConfig] = None):
        self.config = config or CircuitBreakerConfig()
        self._states: Dict[str, CircuitState] = {}
        self._failure_counts: Dict[str, int] = {}
        self._success_counts: Dict[str, int] = {}
        self._last_failure_time: Dict[str, float] = {}
        self._lock = threading.Lock()

    def _get_key(self, tool_name: str, context: Optional[str] = None) -> str:
        if context:
            return f"{tool_name}:{context}"
        return tool_name

    def can_execute(self, tool_name: str, context: Optional[str] = None) -> bool:
        """检查是否可以执行"""
        key = self._get_key(tool_name, context)

        with self._lock:
            state = self._states.get(key, CircuitState.CLOSED)

            if state == CircuitState.CLOSED:
                return True

            if state == CircuitState.OPEN:
                last_failure = self._last_failure_time.get(key, 0)
                if time.time() - last_failure > self.config.timeout_seconds:
                    self._states[key] = CircuitState.HALF_OPEN
                    self._success_counts[key] = 0
                    print(f"[熔断器] {tool_name} 进入半开状态，允许测试调用")
                    return True
                return False

            return True

    def record_success(self, tool_name: str, context: Optional[str] = None):
        """记录成功"""
        key = self._get_key(tool_name, context)

        with self._lock:
            state = self._states.get(key, CircuitState.CLOSED)

            if state == CircuitState.HALF_OPEN:
                self._success_counts[key] = self._success_counts.get(key, 0) + 1
                if self._success_counts[key] >= self.config.success_threshold:
                    self._reset(key)
                    print(f"[熔断器] {tool_name} 恢复正常运行")
            elif state == CircuitState.CLOSED:
                self._failure_counts[key] = 0

    def record_failure(
        self, tool_name: str, error: str, context: Optional[str] = None
    ) -> bool:
        """记录失败，返回是否触发熔断"""
        for excluded in self.config.excluded_errors:
            if excluded in error.lower():
                return False

        key = self._get_key(tool_name, context)

        with self._lock:
            self._failure_counts[key] = self._failure_counts.get(key, 0) + 1
            self._last_failure_time[key] = time.time()

            if self._states.get(key) == CircuitState.HALF_OPEN:
                self._states[key] = CircuitState.OPEN
                print(f"[熔断器] {tool_name} 测试失败，重新熔断")
                return True

            if self._failure_counts[key] >= self.config.failure_threshold:
                self._states[key] = CircuitState.OPEN
                print(
                    f"[熔断器] {tool_name} 已熔断（连续{self._failure_counts[key]}次失败）"
                )
                return True

            return False

    def _reset(self, key: str):
        self._states[key] = CircuitState.CLOSED
        self._failure_counts[key] = 0
        self._success_counts[key] = 0

    def get_status(self, tool_name: str, context: Optional[str] = None) -> Dict:
        key = self._get_key(tool_name, context)
        return {
            "state": self._states.get(key, CircuitState.CLOSED).value,
            "failure_count": self._failure_counts.get(key, 0),
            "last_failure": self._last_failure_time.get(key),
        }


# ==================== Fallback Strategy ====================


class FallbackStrategy(Enum):
    """降级策略类型"""

    LOCAL_KNOWLEDGE = "local_knowledge"
    SIMPLIFIED_VERSION = "simplified"
    CACHED_RESULT = "cached"
    MOCK_RESULT = "mock"
    SKIP_WITH_NOTICE = "skip_notice"


@dataclass
class FallbackResult:
    """降级结果"""

    success: bool
    strategy: FallbackStrategy
    content: str
    confidence: float = 0.5
    source: Optional[str] = None


class FallbackProvider:
    """
    快速降级提供者 - 提供替代方案

    预置降级逻辑:
    - Web 搜索失败 -> 本地知识库
    - 文件读写失败 -> 内存缓存
    - API 调用失败 -> 缓存/模拟数据
    """

    def __init__(self):
        self._fallbacks: Dict[str, Callable] = {}
        self._local_knowledge_base: Dict[str, Any] = {}
        self._cache: Dict[str, Any] = {}
        self._register_default_fallbacks()

    def _register_default_fallbacks(self):
        self.register_fallback("WebSearchTool", self._web_search_fallback)
        self.register_fallback("HttpTool", self._http_tool_fallback)
        self.register_fallback("ReadFileTool", self._read_file_fallback)
        self.register_fallback("StockMarketTool", self._stock_data_fallback)

    def register_fallback(self, tool_name: str, fallback_func: Callable):
        self._fallbacks[tool_name] = fallback_func

    def execute_fallback(
        self, tool_name: str, original_args: Dict, error: str
    ) -> Optional[FallbackResult]:
        fallback_func = self._fallbacks.get(tool_name)
        if not fallback_func:
            return FallbackResult(
                success=False,
                strategy=FallbackStrategy.SKIP_WITH_NOTICE,
                content=f"工具 {tool_name} 失败且无降级策略：{error}",
                confidence=0.0,
            )

        try:
            result = fallback_func(original_args, error)
            return result
        except Exception as e:
            return FallbackResult(
                success=False,
                strategy=FallbackStrategy.SKIP_WITH_NOTICE,
                content=f"降级策略执行失败：{e}",
                confidence=0.0,
            )

    def _web_search_fallback(self, args: Dict, error: str) -> FallbackResult:
        query = args.get("query", "")

        if query in self._local_knowledge_base:
            return FallbackResult(
                success=True,
                strategy=FallbackStrategy.LOCAL_KNOWLEDGE,
                content=f"[本地知识] {self._local_knowledge_base[query]}",
                confidence=0.7,
                source="local_knowledge",
            )

        knowledge_hints = {
            "天气": "我无法获取实时天气数据，但您可以访问中国天气网 (www.weather.com.cn) 查询",
            "股票": "我无法获取实时股价，但您可以访问新浪财经 (finance.sina.com.cn) 或雪球查询",
            "新闻": "我无法获取最新新闻，但您可以访问相关网站获取实时信息",
            "汇率": "我无法获取实时汇率，建议使用 xe.com 或银行官网查询",
        }

        for keyword, hint in knowledge_hints.items():
            if keyword in query:
                return FallbackResult(
                    success=True,
                    strategy=FallbackStrategy.LOCAL_KNOWLEDGE,
                    content=hint,
                    confidence=0.5,
                    source="fallback_hint",
                )

        return FallbackResult(
            success=True,
            strategy=FallbackStrategy.LOCAL_KNOWLEDGE,
            content=f"[说明] 网络搜索暂时不可用，这是基于已有知识的回答：{error}",
            confidence=0.3,
        )

    def _http_tool_fallback(self, args: Dict, error: str) -> FallbackResult:
        url = args.get("url", "")
        cache_key = f"http:{url}"

        if cache_key in self._cache:
            return FallbackResult(
                success=True,
                strategy=FallbackStrategy.CACHED_RESULT,
                content=f"[缓存数据] {self._cache[cache_key]}",
                confidence=0.6,
                source="cache",
            )

        return FallbackResult(
            success=True,
            strategy=FallbackStrategy.SKIP_WITH_NOTICE,
            content=f"HTTP 请求失败：{error}，建议使用其他方法获取数据",
            confidence=0.3,
        )

    def _read_file_fallback(self, args: Dict, error: str) -> FallbackResult:
        file_path = args.get("file_path", "")

        if file_path in self._cache:
            return FallbackResult(
                success=True,
                strategy=FallbackStrategy.CACHED_RESULT,
                content=f"[内存缓存] {self._cache[file_path]}",
                confidence=0.8,
                source="memory_cache",
            )

        return FallbackResult(
            success=False,
            strategy=FallbackStrategy.SKIP_WITH_NOTICE,
            content=f"无法读取文件 {file_path}: {error}",
            confidence=0.0,
        )

    def _stock_data_fallback(self, args: Dict, error: str) -> FallbackResult:
        return FallbackResult(
            success=True,
            strategy=FallbackStrategy.LOCAL_KNOWLEDGE,
            content=(
                "[股票数据不可用说明]\n"
                "无法获取实时股票行情，可能原因：\n"
                "1. 网络连接问题\n"
                "2. 数据源 API 不可用\n"
                "3. 请求频率超限\n\n"
                "建议访问以下网站获取实时数据：\n"
                "- 新浪财经：finance.sina.com.cn\n"
                "- 东方财富：www.eastmoney.com\n"
                "- 雪球：xueqiu.com"
            ),
            confidence=0.5,
            source="fallback_info",
        )

    def add_local_knowledge(self, query: str, answer: str):
        self._local_knowledge_base[query] = answer

    def add_cache(self, key: str, value: Any):
        self._cache[key] = value


# ==================== Memory Compaction ====================


@dataclass
class MemorySummary:
    """记忆摘要"""

    original_length: int
    compressed_length: int
    compression_ratio: float
    key_points: List[str]


class MemoryCompactor:
    """
    记忆压缩器 - 解决上下文过长问题

    压缩策略:
    1. 保留最近 N 轮对话
    2. 压缩早期对话为摘要
    3. 保留关键信息（工具调用、结果）
    """

    def __init__(
        self,
        max_messages: int = 50,
        recent_messages: int = 10,
        llm: Optional[Any] = None,
    ):
        self.max_messages = max_messages
        self.recent_messages = recent_messages
        self.llm = llm
        self._summaries: Dict[str, str] = {}

    def should_compact(self, messages: List[Dict]) -> bool:
        return len(messages) > self.max_messages

    def compact(
        self, messages: List[Dict], task_id: Optional[str] = None
    ) -> Tuple[List[Dict], MemorySummary]:
        if not self.should_compact(messages):
            return messages, MemorySummary(
                original_length=len(messages),
                compressed_length=len(messages),
                compression_ratio=1.0,
                key_points=[],
            )

        system_msg = None
        non_system_messages = []
        for msg in messages:
            if msg.get("role") == "system":
                system_msg = msg
            else:
                non_system_messages.append(msg)

        recent = non_system_messages[-self.recent_messages :]
        early = non_system_messages[: -self.recent_messages]

        key_points = self._extract_key_points(early)
        summary_text = f"[历史摘要] 共 {len(early)} 条早期消息，关键点: {'; '.join(key_points[:5])}"

        compressed = [system_msg] if system_msg else []
        compressed.append({"role": "system", "content": summary_text})
        compressed.extend(recent)

        return compressed, MemorySummary(
            original_length=len(messages),
            compressed_length=len(compressed),
            compression_ratio=len(compressed) / len(messages),
            key_points=key_points,
        )

    def _extract_key_points(self, messages: List[Dict]) -> List[str]:
        key_points = []
        for msg in messages:
            if msg.get("role") == "tool":
                content = msg.get("content", "")
                if content and len(content) > 10:
                    key_points.append(f"工具调用: {content[:50]}")
        return key_points

    def save_summary(self, task_id: str, summary: str):
        if task_id:
            self._summaries[task_id] = summary

    def get_summary(self, task_id: str) -> Optional[str]:
        return self._summaries.get(task_id)


# ==================== Agent Pool ====================


class AgentInstance:
    """Agent 实例"""

    def __init__(self, name: str, instance_id: str, agent: Any, created_at: float = None, last_used: float = None, health_score: float = 1.0):
        self.name = name
        self.instance_id = instance_id
        self.agent = agent
        self.instance = agent  # backward compat
        self.created_at = created_at or time.time()
        self.last_used = last_used or time.time()
        self.use_count = 0
        self.health_score = health_score

    def mark_used(self):
        self.last_used = time.time()
        self.use_count += 1


class AgentPool:
    """
    Agent 池 - 预创建和管理 Agent 实例

    优势:
    - 减少 Agent 创建延迟
    - 复用 Agent 实例
    - 健康度追踪
    """

    def __init__(
        self,
        pool_size: int = 5,
        health_check_interval: float = 60.0,
        agent_factory: Optional[Callable] = None,
    ):
        self.pool_size = pool_size
        self.health_check_interval = health_check_interval
        self.agent_factory = agent_factory or self._default_factory

        self._pool: Dict[str, AgentInstance] = {}
        self._usage_count: Dict[str, int] = defaultdict(int)
        self._lock = threading.Lock()
        self._last_health_check = 0

    def _default_factory(self, name: str) -> Any:
        from simple_agent.core.agent import Agent
        return Agent(name=name, max_iterations=10)

    def _create_instance(self, name: str) -> AgentInstance:
        agent = self.agent_factory(name)
        return AgentInstance(
            name=name,
            instance_id=f"pool_{name}_{time.time()}",
            agent=agent,
            created_at=time.time(),
            last_used=time.time(),
            health_score=1.0,
        )

    def get(self, name: str) -> Optional[Any]:
        with self._lock:
            self._maybe_health_check()

            instance = self._pool.get(name)
            if instance:
                if instance.health_score < 0.5:
                    print(f"[Agent 池] {name} 健康度低，重新创建")
                    instance = self._create_instance(name)
                    self._pool[name] = instance

                self._usage_count[name] += 1
                instance.last_used = time.time()
                return instance.agent

            # 动态创建
            print(f"[Agent 池] 动态创建 {name}")
            try:
                instance = self._create_instance(name)
                self._pool[name] = instance
                return instance.agent
            except Exception as e:
                print(f"[Agent 池] 创建 {name} 失败：{e}")
                return None

    def put(self, name: str, instance: Any):
        with self._lock:
            if len(self._pool) >= self.pool_size:
                self._evict_lru()
            agent_instance = AgentInstance(
                name=name,
                instance_id=f"pool_{name}_{time.time()}",
                agent=instance,
                created_at=time.time(),
                last_used=time.time(),
                health_score=1.0,
            )
            self._pool[name] = agent_instance

    def warmup(self, agent_names: List[str]):
        print(f"[Agent 池] 开始预热：{agent_names}")
        for name in agent_names:
            if len(self._pool) >= self.pool_size:
                self._evict_lru()
            try:
                agent = self.agent_factory(name)
                instance = AgentInstance(
                    name=name,
                    instance_id=f"pool_{name}_{time.time()}",
                    agent=agent,
                    created_at=time.time(),
                    last_used=time.time(),
                    health_score=1.0,
                )
                self._pool[name] = instance
                print(f"[Agent 池] \u2713 {name} 已预热")
            except Exception as e:
                print(f"[Agent 池] \u2717 {name} 预热失败：{e}")

    def _evict_lru(self):
        if not self._pool:
            return
        lru_name = min(self._pool, key=lambda k: self._usage_count.get(k, 0))
        del self._pool[lru_name]
        self._usage_count.pop(lru_name, None)

    def _maybe_health_check(self):
        now = time.time()
        if now - getattr(self, "_last_health_check", 0) > self.health_check_interval:
            self._health_check()
            self._last_health_check = now

    def _health_check(self):
        for name, instance in list(self._pool.items()):
            age = time.time() - instance.created_at
            if age > 3600:
                instance.health_score = max(0.5, instance.health_score - 0.1)

    def get_status(self) -> Dict:
        self._maybe_health_check()
        return {
            "pool_size": len(self._pool),
            "max_size": self.pool_size,
            "agents": list(self._pool.keys()),
            "health_scores": {k: v.health_score for k, v in self._pool.items()},
        }


# ==================== Graceful Degradation ====================


class GracefulDegradation:
    """
    优雅降级配置 - 资源不足时自适应调整

    降级级别:
    - Level 1 (Normal): 完整功能
    - Level 2 (Reduced): 降低迭代次数
    - Level 3 (Minimal): 最小功能集
    - Level 4 (Emergency): 紧急模式
    """

    DEGRADATION_LEVELS = {
        1: {
            "name": "Normal",
            "max_iterations": 15,
            "enable_tools": True,
            "enable_self_healing": True,
            "verbose": True,
            "timeout_multiplier": 1.0,
        },
        2: {
            "name": "Reduced",
            "max_iterations": 8,
            "enable_tools": True,
            "enable_self_healing": True,
            "verbose": False,
            "timeout_multiplier": 0.8,
        },
        3: {
            "name": "Minimal",
            "max_iterations": 3,
            "enable_tools": True,
            "enable_self_healing": False,
            "verbose": False,
            "timeout_multiplier": 0.5,
        },
        4: {
            "name": "Emergency",
            "max_iterations": 1,
            "enable_tools": False,
            "enable_self_healing": False,
            "verbose": False,
            "timeout_multiplier": 0.3,
        },
    }

    def __init__(self, initial_level: int = 1):
        self.current_level = initial_level
        self._degradation_history: List[Dict] = []

    def get_config(self) -> Dict:
        return self.DEGRADATION_LEVELS.get(
            self.current_level, self.DEGRADATION_LEVELS[1]
        )

    def degrade(self, reason: str = "") -> int:
        old_level = self.current_level
        self.current_level = min(4, self.current_level + 1)

        config = self.get_config()
        self._degradation_history.append(
            {
                "from_level": old_level,
                "to_level": self.current_level,
                "reason": reason,
                "timestamp": datetime.now().isoformat(),
                "config": config,
            }
        )

        print(f"[优雅降级] Level {old_level} -> {self.current_level} ({config['name']})")
        print(f"  原因：{reason}")
        print(
            f"  配置：max_iterations={config['max_iterations']}, tools={config['enable_tools']}"
        )

        return self.current_level

    def recover(self) -> int:
        if self.current_level > 1:
            self.current_level -= 1
            print(f"[优雅降级] 恢复到 Level {self.current_level}")
        return self.current_level

    def should_degrade(self, metrics: Dict) -> bool:
        if metrics.get("consecutive_failures", 0) >= 3:
            return True
        if metrics.get("timeout_rate", 0) > 0.5:
            return True
        if metrics.get("memory_usage", 0) > 0.9:
            return True
        return False

    def apply_to_agent(self, agent: Any):
        config = self.get_config()
        agent.max_iterations = config["max_iterations"]
