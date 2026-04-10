"""
Layer 9: Inbound Context
Auto-injected conversation context and immediate context management
"""

from typing import Dict, Any, List, Optional
from dataclasses import dataclass


@dataclass
class ConversationContext:
    """Represents conversation context"""

    messages: List[Dict[str, Any]]
    current_turn: int
    shared_files: List[str]
    clipboard_content: Optional[str]
    tool_results: List[Dict[str, Any]]

    def get_recent_context(self, max_messages: int = 5) -> List[Dict[str, Any]]:
        """Get recent conversation context"""
        return self.messages[-max_messages:] if self.messages else []

    def get_tool_results(self) -> List[Dict[str, Any]]:
        """Get recent tool results"""
        return self.tool_results[-3:] if self.tool_results else []


class InboundContext:
    """Layer 9: Inbound Context - Auto-injected conversation context"""

    def __init__(self):
        self.conversation_context: Optional[ConversationContext] = None

    def set_conversation_context(self, context: ConversationContext):
        """Set conversation context"""
        self.conversation_context = context

    def get_inbound_context(self) -> Dict[str, Any]:
        """Get complete inbound context"""
        if not self.conversation_context:
            return {}

        return {
            "recent_messages": self.conversation_context.get_recent_context(),
            "tool_results": self.conversation_context.get_tool_results(),
            "shared_files": self.conversation_context.shared_files,
            "clipboard_content": self.conversation_context.clipboard_content,
            "current_turn": self.conversation_context.current_turn,
        }

    def get_inbound_prompt(self) -> str:
        """Get inbound context as system prompt format"""
        if not self.conversation_context:
            return ""

        context = self.get_inbound_context()
        prompt = "## Current Conversation Context\n"

        if context["recent_messages"]:
            prompt += "### Recent Messages:\n"
            for i, msg in enumerate(context["recent_messages"]):
                role = msg.get("role", "unknown")
                content = msg.get("content", "")[:200]
                prompt += f"- {role.upper()}: {content}\n"

        if context["tool_results"]:
            prompt += "\n### Recent Tool Results:\n"
            for result in context["tool_results"]:
                tool_name = result.get("tool_name", "unknown")
                output = result.get("output", "")[:200]
                prompt += f"- {tool_name}: {output}\n"

        if context["shared_files"]:
            prompt += "\n### Shared Files:\n"
            for file in context["shared_files"]:
                prompt += f"- {file}\n"

        if context["clipboard_content"]:
            clipboard_preview = context["clipboard_content"][:200]
            prompt += f"\n### Clipboard Content:\n{clipboard_preview}\n"

        return prompt.strip()
