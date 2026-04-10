"""
9-Layer System Prompt Assembler
Integrates all 9 layers into a complete system prompt
"""

from typing import Dict, Any, Optional
from .core_instructions import CoreInstructions
from .tool_definitions import ToolDefinitions
from .skills_registry import SkillsRegistry
from .model_aliases import ModelAliases
from .protocol_specifications import ProtocolSpecifications
from .runtime_information import RuntimeInformation
from .workspace_files import WorkspaceFiles
from .bootstrap_hook_system import BootstrapHookSystem
from .inbound_context import InboundContext, ConversationContext


class NineLayerSystemPrompt:
    """Complete 9-layer system prompt assembler"""

    def __init__(
        self,
        workspace_dir: Optional[str] = None,
        hooks_dir: Optional[str] = None,
        skills_dir: Optional[str] = None,
    ):
        self.workspace_dir = workspace_dir or "."
        self.hooks_dir = hooks_dir or f"{self.workspace_dir}/.openclaw/hooks"
        self.skills_dir = skills_dir or f"{self.workspace_dir}/skills"

        self.core_instructions = CoreInstructions()
        self.tool_definitions = ToolDefinitions()
        self.skills_registry = SkillsRegistry(self.skills_dir)
        self.model_aliases = ModelAliases()
        self.protocol_specifications = ProtocolSpecifications()
        self.runtime_information = RuntimeInformation()
        self.workspace_files = WorkspaceFiles(self.workspace_dir)
        self.bootstrap_hook_system = BootstrapHookSystem(self.hooks_dir)
        self.inbound_context = InboundContext()

    def build_system_prompt(
        self,
        context: Optional[Dict[str, Any]] = None,
        conversation_context: Optional[ConversationContext] = None,
    ) -> str:
        """Build complete system prompt from all 9 layers"""
        if conversation_context:
            self.inbound_context.set_conversation_context(conversation_context)

        layers = []

        layers.append(self.core_instructions.get_system_prompt())

        tool_prompt = "## Tool Definitions\n"
        for tool in self.tool_definitions.get_all_tools():
            tool_prompt += f"### {tool.name}\n{tool.description}\n\n"
        layers.append(tool_prompt)

        skills_prompt = "## Skills Registry\n"
        skills = self.skills_registry.get_all_skills()
        if skills:
            for skill in skills:
                capabilities = skill.get_capabilities()
                skills_prompt += (
                    f"### {skill.name}\nCapabilities: {', '.join(capabilities)}\n\n"
                )
        else:
            skills_prompt += "No skills discovered.\n"
        layers.append(skills_prompt)

        aliases_prompt = "## Model Aliases\n"
        aliases = self.model_aliases.get_all_aliases()
        for alias, model_id in aliases.items():
            aliases_prompt += f"- {alias} → {model_id}\n"
        layers.append(aliases_prompt)

        protocols_prompt = "## Protocol Specifications\n"
        protocols_prompt += "The following communication protocols are available:\n"
        protocols_prompt += (
            "- Silent Replies: Use <thinking>...</thinking> for internal reasoning\n"
        )
        protocols_prompt += (
            "- Heartbeats: Use <heartbeat>...</heartbeat> for long-running operations\n"
        )
        protocols_prompt += (
            "- Reply Tags: Use <action>, <result>, <error> for structured responses\n"
        )
        layers.append(protocols_prompt)

        layers.append(self.runtime_information.get_runtime_prompt())

        workspace_prompt = self.workspace_files.get_workspace_prompt()
        if workspace_prompt:
            layers.append(workspace_prompt)

        hook_context = context or {}
        hook_context.update(
            {
                "tools": self.tool_definitions.get_tool_names(),
                "agents": self.skills_registry.get_skill_names(),
                "workspace_dir": self.workspace_dir,
                "current_time": self.runtime_information.current_time,
            }
        )
        bootstrap_prompt = self.bootstrap_hook_system.execute_all_hooks(hook_context)
        if bootstrap_prompt:
            layers.append(f"## Bootstrap Hook System\n{bootstrap_prompt}")

        inbound_prompt = self.inbound_context.get_inbound_prompt()
        if inbound_prompt:
            layers.append(inbound_prompt)

        full_prompt = "\n\n".join(layers)
        return full_prompt

    def get_layer_info(self) -> Dict[str, str]:
        """Get information about each layer"""
        return {
            "layer_1_core_instructions": "Immutable agent DNA and behavioral rules",
            "layer_2_tool_definitions": "JSON Schema-based tool definitions",
            "layer_3_skills_registry": "Auto-discovered capability modules",
            "layer_4_model_aliases": "Short identifiers for LLM backends",
            "layer_5_protocol_specifications": "Communication protocols (silent replies, heartbeats, reply tags)",
            "layer_6_runtime_information": "Environment context injection",
            "layer_7_workspace_files": "User-editable static configuration (IDENTITY.md, AGENTS.md, MEMORY.md)",
            "layer_8_bootstrap_hook_system": "Programmatic runtime context injection",
            "layer_9_inbound_context": "Auto-injected conversation context",
        }

    def update_active_model(self, model_id: str):
        """Update active model across layers"""
        self.runtime_information.update_active_model(model_id)

    def update_environment(self, environment: str):
        """Update environment across layers"""
        self.runtime_information.update_environment(environment)
