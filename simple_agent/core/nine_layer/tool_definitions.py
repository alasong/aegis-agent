"""
Layer 2: Tool Definitions
JSON Schema-based tool definitions for structured LLM tool calls
"""

from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field


@dataclass
class ToolDefinition:
    """Structured tool definition with JSON Schema"""

    name: str
    description: str
    parameters: Dict[str, Any]
    required: List[str] = field(default_factory=list)

    def to_openai_format(self) -> Dict[str, Any]:
        """Convert to OpenAI function calling format"""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": self.parameters,
                    "required": self.required,
                },
            },
        }

    def to_json_schema(self) -> Dict[str, Any]:
        """Return full JSON Schema representation"""
        return {
            "name": self.name,
            "description": self.description,
            "parameters": {
                "type": "object",
                "properties": self.parameters,
                "required": self.required,
            },
        }


class ToolDefinitions:
    """Layer 2: Tool Definitions - Structured tool registry"""

    def __init__(self):
        self.tools: Dict[str, ToolDefinition] = {}
        self._initialize_default_tools()

    def _initialize_default_tools(self):
        """Initialize default tool definitions"""
        # Execute shell command
        self.add_tool(
            ToolDefinition(
                name="execute_shell",
                description="Execute a shell command in the workspace",
                parameters={
                    "command": {
                        "type": "string",
                        "description": "The shell command to execute",
                    },
                    "working_dir": {
                        "type": "string",
                        "description": "Working directory for command execution",
                    },
                },
                required=["command"],
            )
        )

        # Invoke agent
        self.add_tool(
            ToolDefinition(
                name="invoke_agent",
                description="Invoke a specific agent with given parameters",
                parameters={
                    "agent_name": {
                        "type": "string",
                        "description": "Name of the agent to invoke",
                    },
                    "task": {
                        "type": "string",
                        "description": "Task description for the agent",
                    },
                    "parameters": {
                        "type": "object",
                        "description": "Additional parameters for the agent",
                        "properties": {},
                        "additionalProperties": True,
                    },
                },
                required=["agent_name", "task"],
            )
        )

        # Web search
        self.add_tool(
            ToolDefinition(
                name="web_search",
                description="Perform web search for information retrieval",
                parameters={
                    "query": {"type": "string", "description": "Search query"},
                    "fetch_content": {
                        "type": "boolean",
                        "description": "Whether to fetch full content or just URLs",
                    },
                },
                required=["query"],
            )
        )

        # File operations
        self.add_tool(
            ToolDefinition(
                name="read_file",
                description="Read content from a file",
                parameters={
                    "file_path": {
                        "type": "string",
                        "description": "Path to the file to read",
                    }
                },
                required=["file_path"],
            )
        )

        self.add_tool(
            ToolDefinition(
                name="write_file",
                description="Write content to a file",
                parameters={
                    "file_path": {
                        "type": "string",
                        "description": "Path to the file to write",
                    },
                    "content": {
                        "type": "string",
                        "description": "Content to write to the file",
                    },
                },
                required=["file_path", "content"],
            )
        )

    def add_tool(self, tool: ToolDefinition):
        """Add a tool definition"""
        self.tools[tool.name] = tool

    def get_tool(self, name: str) -> Optional[ToolDefinition]:
        """Get tool definition by name"""
        return self.tools.get(name)

    def get_all_tools(self) -> List[ToolDefinition]:
        """Get all tool definitions"""
        return list(self.tools.values())

    def get_openai_tools(self) -> List[Dict[str, Any]]:
        """Get all tools in OpenAI format"""
        return [tool.to_openai_format() for tool in self.tools.values()]

    def get_tool_names(self) -> List[str]:
        """Get all tool names"""
        return list(self.tools.keys())
