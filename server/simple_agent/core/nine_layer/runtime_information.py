"""
Layer 6: Runtime Information
Current runtime environment context injection
"""

import os
import platform
import getpass
from datetime import datetime
from typing import Dict, Any


class RuntimeInformation:
    """Layer 6: Runtime Information - Environment context injection"""

    def __init__(self):
        self.timestamp = datetime.now().isoformat()
        self.current_time = self.timestamp
        self.active_model = "anthropic/claude-opus-4-5"
        self.environment = os.getenv("ENVIRONMENT", "development")
        self.os_info = f"{platform.system()} {platform.release()}"
        self.architecture = platform.machine()
        self.username = getpass.getuser()
        self.working_directory = os.getcwd()
        self.home_directory = os.path.expanduser("~")
        self.python_version = platform.python_version()
        self.process_id = os.getpid()

    def get_runtime_context(self) -> Dict[str, Any]:
        """Get complete runtime context as dictionary"""
        return {
            "current_time": self.current_time,
            "active_model": self.active_model,
            "environment": self.environment,
            "os_info": self.os_info,
            "architecture": self.architecture,
            "username": self.username,
            "working_directory": self.working_directory,
            "home_directory": self.home_directory,
            "python_version": self.python_version,
            "process_id": self.process_id,
        }

    def get_runtime_prompt(self) -> str:
        """Get runtime information as system prompt format"""
        context = self.get_runtime_context()
        prompt = "## Runtime Information\n"
        for key, value in context.items():
            prompt += f"{key.replace('_', ' ').title()}: {value}\n"
        return prompt

    def update_active_model(self, model_id: str):
        """Update active model"""
        self.active_model = model_id
        self.timestamp = datetime.now().isoformat()
        self.current_time = self.timestamp

    def update_environment(self, environment: str):
        """Update environment"""
        self.environment = environment
