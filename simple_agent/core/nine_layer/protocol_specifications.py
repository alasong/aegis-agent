"""
Layer 5: Protocol Specifications
Standardized communication protocols for agent interactions
"""

from typing import Dict, List, Optional
from enum import Enum


class ProtocolType(Enum):
    """Types of communication protocols"""

    SILENT_REPLY = "silent_reply"
    HEARTBEAT = "heartbeat"
    REPLY_TAGS = "reply_tags"


class SilentReplyProtocol:
    """Silent replies for internal reasoning without user output"""

    @staticmethod
    def wrap_thinking(content: str) -> str:
        """Wrap internal reasoning content"""
        return f"<thinking>\n{content}\n</thinking>"

    @staticmethod
    def is_silent_reply(content: str) -> bool:
        """Check if content is a silent reply"""
        return "<thinking>" in content and "</thinking>" in content

    @staticmethod
    def extract_thinking(content: str) -> str:
        """Extract thinking content from silent reply"""
        if not SilentReplyProtocol.is_silent_reply(content):
            return ""

        start = content.find("<thinking>") + len("<thinking>")
        end = content.find("</thinking>")
        if start == -1 or end == -1:
            return ""

        return content[start:end].strip()


class HeartbeatProtocol:
    """Heartbeat signals for long-running operations"""

    @staticmethod
    def create_heartbeat(
        operation: str, progress: str = "", status: str = "working"
    ) -> str:
        """Create heartbeat message"""
        return f"<heartbeat operation='{operation}' status='{status}'>{progress}</heartbeat>"

    @staticmethod
    def is_heartbeat(content: str) -> bool:
        """Check if content is a heartbeat"""
        return "<heartbeat" in content and "</heartbeat>" in content

    @staticmethod
    def parse_heartbeat(content: str) -> Dict[str, str]:
        """Parse heartbeat message"""
        if not HeartbeatProtocol.is_heartbeat(content):
            return {}

        result = {}
        start = content.find("<heartbeat")
        end = content.find(">", start)
        if start == -1 or end == -1:
            return {}

        tag_content = content[start + 10 : end]
        parts = tag_content.split("'")

        for i in range(0, len(parts) - 1, 2):
            if i + 1 < len(parts):
                key = parts[i].strip()
                value = parts[i + 1].strip()
                if key and value:
                    result[key.replace(" ", "").replace("=", "")] = value

        content_start = end + 1
        content_end = content.find("</heartbeat>")
        if content_start < content_end:
            result["content"] = content[content_start:content_end].strip()

        return result


class ReplyTagsProtocol:
    """Structured XML-style reply tags for parsing responses"""

    @staticmethod
    def wrap_action(action: str, content: str) -> str:
        """Wrap action with reply tag"""
        return f"<action>{action}</action>\n<result>{content}</result>"

    @staticmethod
    def wrap_error(error: str) -> str:
        """Wrap error with reply tag"""
        return f"<error>{error}</error>"

    @staticmethod
    def is_tagged_reply(content: str) -> bool:
        """Check if content contains reply tags"""
        return any(
            tag in content for tag in ["<action>", "<result>", "<error>", "<thinking>"]
        )

    @staticmethod
    def parse_tags(content: str) -> Dict[str, str]:
        """Parse all reply tags from content"""
        result = {}

        if "<action>" in content and "</action>" in content:
            start = content.find("<action>") + len("<action>")
            end = content.find("</action>")
            if start != -1 and end != -1:
                result["action"] = content[start:end].strip()

        if "<result>" in content and "</result>" in content:
            start = content.find("<result>") + len("<result>")
            end = content.find("</result>")
            if start != -1 and end != -1:
                result["result"] = content[start:end].strip()

        if "<error>" in content and "</error>" in content:
            start = content.find("<error>") + len("<error>")
            end = content.find("</error>")
            if start != -1 and end != -1:
                result["error"] = content[start:end].strip()

        return result


class ProtocolSpecifications:
    """Layer 5: Protocol Specifications - Standardized communication protocols"""

    def __init__(self):
        self.silent_reply = SilentReplyProtocol()
        self.heartbeat = HeartbeatProtocol()
        self.reply_tags = ReplyTagsProtocol()
        self.protocols = {
            ProtocolType.SILENT_REPLY: self.silent_reply,
            ProtocolType.HEARTBEAT: self.heartbeat,
            ProtocolType.REPLY_TAGS: self.reply_tags,
        }

    def get_protocol(self, protocol_type: ProtocolType):
        """Get protocol by type"""
        return self.protocols.get(protocol_type)

    def apply_protocols(self, content: str, protocol_types: List[ProtocolType]) -> str:
        """Apply multiple protocols to content"""
        result = content
        for protocol_type in protocol_types:
            protocol = self.protocols.get(protocol_type)
            if protocol and hasattr(protocol, "wrap"):
                pass
        return result
