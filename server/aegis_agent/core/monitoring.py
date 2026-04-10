"""
Monitoring - 监控埋点模块

使用统计、性能监控、错误追踪
"""

from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field
from datetime import datetime
import json
import os
from pathlib import Path


@dataclass
class UsageEvent:
    """使用事件"""
    timestamp: str
    event_type: str
    agent: str
    model: str
    latency_ms: float
    tokens_used: int = 0
    success: bool = True
    error: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class Monitoring:
    """监控埋点"""

    def __init__(self, log_dir: str = None):
        self.log_dir = Path(log_dir or os.path.expanduser("~/.claude/monitoring"))
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.events: List[UsageEvent] = []
        self.stats = {
            "total_queries": 0,
            "total_errors": 0,
            "total_tokens": 0,
            "total_latency_ms": 0.0,
            "agent_usage": {},
            "model_usage": {},
        }
        self._load_stats()

    def track(self, event_type: str, agent: str = "unknown", model: str = "unknown",
              latency_ms: float = 0.0, tokens_used: int = 0, success: bool = True,
              error: str = None, metadata: Dict = None):
        event = UsageEvent(
            timestamp=datetime.now().isoformat(),
            event_type=event_type, agent=agent, model=model,
            latency_ms=latency_ms, tokens_used=tokens_used,
            success=success, error=error, metadata=metadata or {}
        )
        self.events.append(event)
        self._update_stats(event)

    def _update_stats(self, event: UsageEvent):
        self.stats["total_queries"] += 1
        self.stats["total_latency_ms"] += event.latency_ms
        self.stats["total_tokens"] += event.tokens_used
        if not event.success:
            self.stats["total_errors"] += 1
        if event.agent not in self.stats["agent_usage"]:
            self.stats["agent_usage"][event.agent] = {"count": 0, "errors": 0}
        self.stats["agent_usage"][event.agent]["count"] += 1
        if not event.success:
            self.stats["agent_usage"][event.agent]["errors"] += 1

    def _load_stats(self):
        stats_file = self.log_dir / "stats.json"
        if stats_file.exists():
            try:
                with open(stats_file, "r") as f:
                    self.stats = json.load(f)
            except: pass

    def _save_stats(self):
        stats_file = self.log_dir / "stats.json"
        try:
            with open(stats_file, "w") as f:
                json.dump(self.stats, f, indent=2)
        except: pass

    def get_stats(self) -> Dict[str, Any]:
        stats = self.stats.copy()
        if stats["total_queries"] > 0:
            stats["avg_latency_ms"] = stats["total_latency_ms"] / stats["total_queries"]
            stats["error_rate"] = stats["total_errors"] / stats["total_queries"]
        return stats


_global_monitor: Optional[Monitoring] = None

def get_monitor() -> Monitoring:
    global _global_monitor
    if _global_monitor is None:
        _global_monitor = Monitoring()
    return _global_monitor

def track_event(*args, **kwargs):
    get_monitor().track(*args, **kwargs)