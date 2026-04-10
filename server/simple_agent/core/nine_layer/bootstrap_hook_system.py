"""
Layer 8: Bootstrap Hook System
Programmatic runtime context injection through hooks
"""

import os
import importlib.util
from typing import Dict, Any, List, Optional, Callable
from pathlib import Path


class BootstrapHook:
    """Represents a bootstrap hook"""

    def __init__(self, name: str, hook_path: str, max_chars: int = 10000):
        self.name = name
        self.hook_path = hook_path
        self.max_chars = max_chars
        self.loaded = False
        self.hook_function = None

    def load(self):
        """Load the hook function"""
        if not self.loaded and os.path.exists(self.hook_path):
            spec = importlib.util.spec_from_file_location(self.name, self.hook_path)
            if spec and spec.loader:
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                if hasattr(module, "hook"):
                    self.hook_function = module.hook
                    self.loaded = True

    def execute(self, context: Dict[str, Any]) -> str:
        """Execute the hook with given context"""
        if not self.loaded:
            self.load()

        if self.hook_function:
            try:
                result = self.hook_function(context)
                if isinstance(result, str):
                    return result[: self.max_chars]
                else:
                    return str(result)[: self.max_chars]
            except Exception as e:
                return f"Hook execution failed: {str(e)}"

        return ""


class BootstrapHookSystem:
    """Layer 8: Bootstrap Hook System - Dynamic context injection"""

    def __init__(self, hooks_dir: Optional[str] = None, max_chars: int = 50000, create_defaults: bool = False):
        self.hooks_dir = hooks_dir or os.path.join(os.getcwd(), ".openclaw", "hooks")
        self.max_chars = max_chars
        self.hooks: Dict[str, BootstrapHook] = {}
        self._discover_hooks(create_defaults=create_defaults)

    def _discover_hooks(self, create_defaults: bool = False):
        """Discover bootstrap hooks from hooks directory"""
        if not os.path.exists(self.hooks_dir):
            os.makedirs(self.hooks_dir, exist_ok=True)

        # Check if directory is empty or has no .py files
        py_files = [
            f
            for f in os.listdir(self.hooks_dir)
            if f.endswith(".py") and not f.startswith("__")
        ]

        if not py_files:
            if create_defaults:
                self._create_default_hooks()
            else:
                self._load_in_memory_defaults()
            return

        for filename in py_files:
            hook_name = filename.removesuffix(".py")
            hook_path = os.path.join(self.hooks_dir, filename)
            self.hooks[hook_name] = BootstrapHook(hook_name, hook_path, self.max_chars)

    def _create_default_hooks(self):
        """Create default hook files"""
        default_hooks = {
            "agent_bootstrap": '''
def hook(context):
    """Primary bootstrap hook for agent context injection"""
    return """## Agent Bootstrap Context
This is dynamically injected context from the agent_bootstrap hook.
You can customize this to add project-specific information,
CI/CD status, database connections, or any other runtime context.
"""
''',
            "before_prompt_build": '''
def hook(context):
    """Execute before prompt is built"""
    import datetime
    return f"""## Build Time Context
Prompt built at: {datetime.datetime.now().isoformat()}
Available tools: {len(context.get('tools', []))}
Active agents: {len(context.get('agents', []))}
"""
''',
        }

        for hook_name, content in default_hooks.items():
            hook_path = os.path.join(self.hooks_dir, f"{hook_name}.py")
            with open(hook_path, "w") as f:
                f.write(content)
            self.hooks[hook_name] = BootstrapHook(hook_name, hook_path, self.max_chars)

    def _load_in_memory_defaults(self):
        """Load default hooks in-memory without writing to disk"""
        import datetime

        def agent_bootstrap_hook(context):
            """Primary bootstrap hook for agent context injection"""
            return """## Agent Bootstrap Context
This is dynamically injected context from the agent_bootstrap hook.
You can customize this to add project-specific information,
CI/CD status, database connections, or any other runtime context.
"""

        def before_prompt_build_hook(context):
            """Execute before prompt is built"""
            return f"""## Build Time Context
Prompt built at: {datetime.datetime.now().isoformat()}
Available tools: {len(context.get('tools', []))}
Active agents: {len(context.get('agents', []))}
"""

        in_memory_hooks = {
            "agent_bootstrap": agent_bootstrap_hook,
            "before_prompt_build": before_prompt_build_hook,
        }

        for hook_name, hook_func in in_memory_hooks.items():
            hook = BootstrapHook(hook_name, "", self.max_chars)
            hook.hook_function = hook_func
            hook.loaded = True
            self.hooks[hook_name] = hook

    def get_hook(self, name: str) -> Optional[BootstrapHook]:
        """Get hook by name"""
        return self.hooks.get(name)

    def get_all_hooks(self) -> List[BootstrapHook]:
        """Get all discovered hooks"""
        return list(self.hooks.values())

    def execute_hook(self, name: str, context: Dict[str, Any]) -> str:
        """Execute specific hook"""
        hook = self.get_hook(name)
        if hook:
            return hook.execute(context)
        return ""

    def execute_all_hooks(self, context: Dict[str, Any]) -> str:
        """Execute all hooks and combine results"""
        results = []
        total_chars = 0

        for hook_name in sorted(self.hooks.keys()):
            hook_result = self.execute_hook(hook_name, context)
            if hook_result.strip():
                if total_chars + len(hook_result) <= self.max_chars:
                    results.append(f"## Hook: {hook_name}\n{hook_result}")
                    total_chars += len(hook_result) + len(f"## Hook: {hook_name}\n")
                else:
                    remaining_chars = self.max_chars - total_chars
                    if remaining_chars > 0:
                        partial_result = hook_result[:remaining_chars]
                        results.append(f"## Hook: {hook_name}\n{partial_result}")
                        total_chars += len(partial_result) + len(
                            f"## Hook: {hook_name}\n"
                        )
                    break

        return "\n\n".join(results)

    def add_hook_directory(self, directory: str):
        """Add additional hooks directory"""
        if os.path.exists(directory):
            temp_system = BootstrapHookSystem(directory, self.max_chars)
            self.hooks.update(temp_system.hooks)
