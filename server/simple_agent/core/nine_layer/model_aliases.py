"""
Layer 4: Model Aliases
Short alias registry for LLM backends
"""

from typing import Dict, Optional


class ModelAliases:
    """Layer 4: Model Aliases - Short identifiers for LLM backends"""

    def __init__(self, aliases: Optional[Dict[str, str]] = None):
        self.aliases = aliases or {
            "gpt4": "openai/gpt-4o",
            "claude": "anthropic/claude-opus-4-5",
            "flash": "google/gemini-2.5-flash",
            "sonnet": "anthropic/claude-3-5-sonnet",
            "opus": "anthropic/claude-3-opus",
            "haiku": "anthropic/claude-3-haiku",
            "gpt3": "openai/gpt-3.5-turbo",
            "mistral": "mistral/mistral-large",
            "llama": "meta/llama-3-70b",
        }

    def get_model_id(self, alias: str) -> Optional[str]:
        """Get full model ID from alias"""
        return self.aliases.get(alias)

    def add_alias(self, alias: str, model_id: str):
        """Add new alias"""
        self.aliases[alias] = model_id

    def remove_alias(self, alias: str):
        """Remove alias"""
        if alias in self.aliases:
            del self.aliases[alias]

    def get_all_aliases(self) -> Dict[str, str]:
        """Get all aliases"""
        return dict(self.aliases)

    def resolve_model(self, model_spec: str) -> str:
        """Resolve model specification to full model ID"""
        if model_spec in self.aliases:
            return self.aliases[model_spec]
        return model_spec
