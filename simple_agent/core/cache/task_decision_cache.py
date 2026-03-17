from collections import OrderedDict
from typing import Any, Optional
import time
from dataclasses import dataclass
from hashlib import md5


@dataclass
class CacheEntry:
    result: Any
    timestamp: float
    ttl: float


class TaskDecisionCache:
    def __init__(self, max_size: int = 1000, default_ttl: float = 3600.0):
        self.max_size = max_size
        self.default_ttl = default_ttl
        self._cache = OrderedDict()
    
    def get(self, key: str) -> Optional[Any]:
        if key not in self._cache:
            return None
        
        entry = self._cache[key]
        
        if time.time() - entry.timestamp > entry.ttl:
            del self._cache[key]
            return None
        
        self._cache.move_to_end(key)
        return entry.result
    
    def set(self, key: str, value: Any, ttl: Optional[float] = None) -> None:
        if ttl is None:
            ttl = self.default_ttl
        
        if len(self._cache) >= self.max_size:
            self._cache.popitem(last=False)
        
        self._cache[key] = CacheEntry(
            result=value,
            timestamp=time.time(),
            ttl=ttl
        )
    
    def delete(self, key: str) -> bool:
        if key in self._cache:
            del self._cache[key]
            return True
        return False
    
    def clear(self) -> None:
        self._cache.clear()
    
    def generate_key(self, task_description: str, context: Optional[dict] = None) -> str:
        combined_str = task_description
        if context:
            context_str = str(sorted(context.items())) if isinstance(context, dict) else str(context)
            combined_str = f"{task_description}|{context_str}"
        
        return md5(combined_str.encode('utf-8')).hexdigest()
    
    def size(self) -> int:
        return len(self._cache)
    
    def cleanup_expired(self) -> int:
        expired_keys = []
        current_time = time.time()
        
        for key, entry in self._cache.items():
            if current_time - entry.timestamp > entry.ttl:
                expired_keys.append(key)
        
        for key in expired_keys:
            del self._cache[key]
        
        return len(expired_keys)


def create_default_cache() -> TaskDecisionCache:
    return TaskDecisionCache()