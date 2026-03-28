"""
Tests for CLI API Client
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
import requests


class TestApiClient:
    """Test ApiClient"""

    def test_init(self):
        """Test ApiClient initialization"""
        from cli.api_client import ApiClient
        client = ApiClient("http://localhost:8000")
        assert client.base_url == "http://localhost:8000"

    def test_is_available_success(self):
        """Test is_available returns True when server is up"""
        from cli.api_client import ApiClient
        client = ApiClient("http://localhost:8000")

        with patch.object(client, '_request') as mock_request:
            mock_request.return_value = {"version": "1.0.0", "uptime": 10}
            assert client.is_available() is True

    def test_is_available_failure(self):
        """Test is_available returns False when server is down"""
        from cli.api_client import ApiClient, ServerNotAvailableError
        client = ApiClient("http://localhost:8000")

        with patch.object(client, '_request') as mock_request:
            mock_request.side_effect = ServerNotAvailableError("Connection refused")
            assert client.is_available() is False

    def test_run_agent(self):
        """Test run_agent returns task_id"""
        from cli.api_client import ApiClient
        client = ApiClient("http://localhost:8000")

        with patch.object(client, '_request') as mock_request:
            mock_request.return_value = {"task_id": "task_123"}
            result = client.run_agent("developer", "test task")
            assert result == "task_123"

    def test_get_task_status(self):
        """Test get_task_status"""
        from cli.api_client import ApiClient
        client = ApiClient("http://localhost:8000")

        with patch.object(client, '_request') as mock_request:
            mock_request.return_value = {
                "task_id": "task_123",
                "status": "completed",
                "output": "done"
            }
            result = client.get_task_status("task_123")
            assert result["status"] == "completed"


class TestApiClientErrors:
    """Test ApiClient error handling"""

    def test_server_not_available_error(self):
        """Test ServerNotAvailableError"""
        from cli.api_client import ServerNotAvailableError
        error = ServerNotAvailableError("Connection refused")
        assert "Connection refused" in str(error)

    def test_api_client_error(self):
        """Test ApiClientError"""
        from cli.api_client import ApiClientError
        error = ApiClientError("API error")
        assert str(error) == "API error"