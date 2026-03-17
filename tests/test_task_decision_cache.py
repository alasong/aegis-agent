from simple_agent.core.cache.task_decision_cache import TaskDecisionCache, create_default_cache


def test_create_cache_with_default_configuration():
    cache = create_default_cache()
    
    assert cache is not None
    assert cache.max_size == 1000
    assert cache.default_ttl == 3600.0
    assert cache.size() == 0


def test_basic_cache_operations():
    cache = TaskDecisionCache(max_size=2, default_ttl=10.0)
    
    cache.set("key1", "value1")
    result = cache.get("key1")
    
    assert result == "value1"
    
    cache.set("key1", "updated_value")
    result = cache.get("key1")
    
    assert result == "updated_value"


def test_cache_eviction_lru():
    cache = TaskDecisionCache(max_size=2, default_ttl=10.0)
    
    cache.set("key1", "value1")
    cache.set("key2", "value2")
    
    cache.get("key1")
    
    cache.set("key3", "value3")
    
    assert cache.get("key1") == "value1"
    assert cache.get("key2") is None
    assert cache.get("key3") == "value3"


def test_cache_expiration():
    cache = TaskDecisionCache(max_size=10, default_ttl=0.1)
    
    cache.set("temp_key", "temp_value")
    assert cache.get("temp_key") == "temp_value"
    
    import time
    time.sleep(0.2)
    
    assert cache.get("temp_key") is None


def test_cache_key_generation():
    cache = TaskDecisionCache()
    
    key1 = cache.generate_key("task description")
    key2 = cache.generate_key("task description")
    
    assert key1 == key2
    
    key3 = cache.generate_key("different task")
    
    assert key1 != key3
    
    key4 = cache.generate_key("task description", {"param": "value"})
    key5 = cache.generate_key("task description", {"param": "value"})
    
    assert key4 == key5
    assert key4 != key1


def test_cache_delete_and_clear():
    cache = TaskDecisionCache()
    
    cache.set("key1", "value1")
    cache.set("key2", "value2")
    
    assert cache.size() == 2
    
    result = cache.delete("key1")
    assert result is True
    assert cache.get("key1") is None
    assert cache.size() == 1
    
    result = cache.delete("nonexistent")
    assert result is False
    
    cache.clear()
    assert cache.size() == 0


def test_cleanup_expired():
    cache = TaskDecisionCache(max_size=10, default_ttl=0.1)
    
    cache.set("expired1", "value1")
    cache.set("expired2", "value2")
    
    import time
    time.sleep(0.2)
    
    assert cache.size() == 2
    
    removed_count = cache.cleanup_expired()
    
    assert removed_count == 2
    assert cache.size() == 0