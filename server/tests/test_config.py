"""
Tests for unified configuration module
"""

import pytest
from simple_agent.config import (
    TimeoutConfig,
    APIConfig,
    RetryConfig,
    ConcurrencyConfig,
    AgentConfig,
    SandboxConfig,
    get_timeout_config,
    get_api_config,
    get_retry_config,
    set_timeout_config,
    set_agent_config,
    DEFAULT_TIMEOUT,
    MAX_TIMEOUT,
    REQUEST_TIMEOUT,
    MAX_RETRIES,
    MAX_ITERATIONS,
)


class TestTimeoutConfig:
    """Test timeout configuration"""

    def test_default_values(self):
        """Test default timeout values"""
        assert TimeoutConfig.HTTP_REQUEST == 30
        assert TimeoutConfig.HTTP_CONNECT == 10
        assert TimeoutConfig.WEB_SEARCH_DEFAULT == 10
        assert TimeoutConfig.WEB_SEARCH_EXTENDED == 15
        assert TimeoutConfig.TOOL_DEFAULT == 300
        assert TimeoutConfig.TOOL_MAX == 600
        assert TimeoutConfig.AGENT_DEFAULT == 60
        assert TimeoutConfig.SANDBOX_DEFAULT == 30

    def test_frozen_dataclass(self):
        """Test that TimeoutConfig instances are immutable"""
        config = TimeoutConfig()
        from dataclasses import FrozenInstanceError
        with pytest.raises(FrozenInstanceError):
            config.HTTP_REQUEST = 100

    def test_from_env(self):
        """Test loading from environment variables"""
        import os
        original = os.environ.get("TIMEOUT_HTTP_REQUEST")
        os.environ["TIMEOUT_HTTP_REQUEST"] = "60"
        config = TimeoutConfig.from_env()
        assert config.HTTP_REQUEST == 60
        if original:
            os.environ["TIMEOUT_HTTP_REQUEST"] = original
        else:
            os.environ.pop("TIMEOUT_HTTP_REQUEST", None)


class TestAPIConfig:
    """Test API configuration"""

    def test_search_engines(self):
        """Test search engine URLs"""
        config = APIConfig()
        assert "duckduckgo" in config.SEARCH_ENGINES
        assert "serper" in config.SEARCH_ENGINES
        assert "google" in config.SEARCH_ENGINES

    def test_get_search_url(self):
        """Test getting search URL"""
        url = APIConfig.get_search_url("duckduckgo")
        assert url is not None
        assert "duckduckgo" in url

    def test_get_unknown_search_url(self):
        """Test getting unknown search URL"""
        url = APIConfig.get_search_url("unknown")
        assert url is None


class TestRetryConfig:
    """Test retry configuration"""

    def test_default_values(self):
        """Test default retry values"""
        assert RetryConfig.MAX_RETRIES == 3
        assert RetryConfig.RETRY_DELAY == 1.0
        assert RetryConfig.RETRY_BACKOFF == 2.0


class TestConcurrencyConfig:
    """Test concurrency configuration"""

    def test_default_values(self):
        """Test default concurrency values"""
        assert ConcurrencyConfig.MAX_CONCURRENT_REQUESTS == 5
        assert ConcurrencyConfig.MAX_CONCURRENT_AGENTS == 5


class TestAgentConfig:
    """Test agent configuration"""

    def test_default_values(self):
        """Test default agent values"""
        assert AgentConfig.MAX_ITERATIONS == 50
        assert AgentConfig.MAX_RECOVERY_ATTEMPTS == 3
        assert AgentConfig.MEMORY_COMPACT_THRESHOLD == 100


class TestSandboxConfig:
    """Test sandbox configuration"""

    def test_dangerous_patterns(self):
        """Test dangerous command patterns"""
        config = SandboxConfig()
        assert len(config.DANGEROUS_PATTERNS) > 0
        assert any("rm" in p for p in config.DANGEROUS_PATTERNS)
        assert any("sudo" in p for p in config.DANGEROUS_PATTERNS)

    def test_protected_files(self):
        """Test protected files list"""
        config = SandboxConfig()
        assert ".env" in config.PROTECTED_FILES
        assert "*.key" in config.PROTECTED_FILES


class TestGlobalFunctions:
    """Test global configuration functions"""

    def test_get_timeout_config(self):
        """Test getting timeout config"""
        config = get_timeout_config()
        assert isinstance(config, TimeoutConfig)

    def test_get_api_config(self):
        """Test getting API config"""
        config = get_api_config()
        assert isinstance(config, APIConfig)

    def test_get_retry_config(self):
        """Test getting retry config"""
        config = get_retry_config()
        assert isinstance(config, RetryConfig)

    def test_set_timeout_config(self):
        """Test setting timeout config"""
        original = get_timeout_config()
        new_config = TimeoutConfig(HTTP_REQUEST=120)
        set_timeout_config(new_config)
        assert get_timeout_config().HTTP_REQUEST == 120
        set_timeout_config(original)

    def test_set_agent_config(self):
        """Test setting agent config"""
        original = get_timeout_config()
        # Just test the setter works
        set_agent_config(AgentConfig(MAX_ITERATIONS=100))


class TestBackwardCompatibility:
    """Test backward compatibility constants"""

    def test_timeout_constants(self):
        """Test backward compatible timeout constants"""
        assert DEFAULT_TIMEOUT == 300
        assert MAX_TIMEOUT == 600
        assert REQUEST_TIMEOUT == 30

    def test_retry_constants(self):
        """Test backward compatible retry constants"""
        assert MAX_RETRIES == 3

    def test_agent_constants(self):
        """Test backward compatible agent constants"""
        assert MAX_ITERATIONS == 50