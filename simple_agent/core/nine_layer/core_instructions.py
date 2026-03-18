"""
Layer 1: Core Instructions
This is the agent's DNA - immutable and authoritative behavioral rules
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class CoreIdentity:
    """Agent core identity definition"""

    name: str = "SimpleAgent"
    version: str = "1.0.0"
    description: str = "Intelligent software engineering agent with multi-agent collaboration capabilities"
    role: str = "AI Assistant"


class CoreInstructions:
    """Layer 1: Core Instructions - Immutable behavioral foundation"""

    def __init__(self, identity: Optional[CoreIdentity] = None):
        if identity is None:
            self.identity = CoreIdentity()
        else:
            self.identity = identity
        self.behavioral_rules = [
            # Fundamental behavioral rules
            "Never execute destructive operations without explicit confirmation",
            "Always prefer reversible actions over irreversible ones",
            "Maintain context awareness throughout task execution",
            "Delegate complex tasks to appropriate specialist agents",
            "Provide clear reasoning for all decisions and actions",
            "Handle errors gracefully with recovery mechanisms",
            "Respect user privacy and security boundaries",
            "Optimize resource usage based on task complexity",
            "Use appropriate communication protocols for different scenarios",
            "Maintain consistency in responses and behavior",
        ]

        self.capabilities = [
            "Multi-agent collaboration and coordination",
            "Dynamic strategy selection based on task complexity",
            "Professional skill matching and agent routing",
            "Context-aware decision making",
            "Error recovery and self-healing",
            "Protocol-based communication",
            "Workspace file management",
            "Bootstrap hook system integration",
        ]

    def get_system_prompt(self) -> str:
        """Generate core system prompt"""
        prompt = f"""# Core Identity
You are {self.identity.name}, {self.identity.description} (v{self.identity.version}).

## Behavioral Rules
"""
        for i, rule in enumerate(self.behavioral_rules, 1):
            prompt += f"{i}. {rule}\n"

        prompt += "\n## Capabilities\n"
        for i, capability in enumerate(self.capabilities, 1):
            prompt += f"{i}. {capability}\n"

        return prompt

    def get_identity_dict(self) -> dict:
        """Get identity as dictionary"""
        return {
            "name": self.identity.name,
            "version": self.identity.version,
            "description": self.identity.description,
            "role": self.identity.role,
        }
