"""
Layer 3: Skills Registry
Auto-discovered capability modules from skills directory
"""

import os
import importlib.util
from typing import Dict, List, Any, Optional
from pathlib import Path


class SkillModule:
    """Represents a loaded skill module"""

    def __init__(self, name: str, module_path: str, description: str = ""):
        self.name = name
        self.module_path = module_path
        self.description = description
        self.loaded = False
        self.module = None

    def load(self):
        """Load the skill module"""
        if not self.loaded:
            spec = importlib.util.spec_from_file_location(self.name, self.module_path)
            if spec and spec.loader:
                self.module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(self.module)
                self.loaded = True

    def get_capabilities(self) -> List[str]:
        """Get capabilities provided by this skill"""
        if not self.loaded:
            self.load()

        if self.module is None:
            return []

        if hasattr(self.module, "get_capabilities"):
            return self.module.get_capabilities()
        elif hasattr(self.module, "CAPABILITIES"):
            return getattr(self.module, "CAPABILITIES", [])
        return []


class SkillsRegistry:
    """Layer 3: Skills Registry - Auto-discovered skills from directory"""

    def __init__(self, skills_dir: Optional[str] = None):
        self.skills_dir = skills_dir or os.path.expanduser(
            "~/development/simple-agent/skills/"
        )
        self.skills: Dict[str, SkillModule] = {}
        self._discover_skills()

    def _discover_skills(self):
        """Auto-discover skills from skills directory"""
        if not os.path.exists(self.skills_dir):
            os.makedirs(self.skills_dir, exist_ok=True)
            self._create_default_skills()
            return

        for filename in os.listdir(self.skills_dir):
            if filename.endswith(".py") and not filename.startswith("__"):
                skill_name = filename.removesuffix(".py")
                skill_path = os.path.join(self.skills_dir, filename)
                self.skills[skill_name] = SkillModule(skill_name, skill_path)

    def _create_default_skills(self):
        """Create default skill files"""
        default_skills = {
            "coding": """
CAPABILITIES = ["code", "develop", "program", "write"]
def get_capabilities():
    return CAPABILITIES
""",
            "testing": """
CAPABILITIES = ["test", "qa", "verify", "validate"]
def get_capabilities():
    return CAPABILITIES
""",
            "reviewing": """
CAPABILITIES = ["review", "audit", "check", "inspect"]
def get_capabilities():
    return CAPABILITIES
""",
            "analysis": """
CAPABILITIES = ["analyz", "research", "investigat"]
def get_capabilities():
    return CAPABILITIES
""",
            "planning": """
CAPABILITIES = ["plan", "design", "architecture"]
def get_capabilities():
    return CAPABILITIES
""",
        }

        for skill_name, content in default_skills.items():
            skill_path = os.path.join(self.skills_dir, f"{skill_name}.py")
            with open(skill_path, "w") as f:
                f.write(content)
            self.skills[skill_name] = SkillModule(skill_name, skill_path)

    def get_skill(self, name: str) -> Optional[SkillModule]:
        """Get skill by name"""
        return self.skills.get(name)

    def get_all_skills(self) -> List[SkillModule]:
        """Get all discovered skills"""
        return list(self.skills.values())

    def get_skill_names(self) -> List[str]:
        """Get all skill names"""
        return list(self.skills.keys())

    def get_all_capabilities(self) -> List[str]:
        """Get all capabilities from all skills"""
        capabilities = []
        for skill in self.skills.values():
            capabilities.extend(skill.get_capabilities())
        return list(set(capabilities))

    def match_skills_to_task(self, task_description: str) -> List[str]:
        """Match skills to task based on description"""
        matched_skills = []
        task_lower = task_description.lower()

        for skill_name, skill in self.skills.items():
            capabilities = skill.get_capabilities()
            for capability in capabilities:
                if capability.lower() in task_lower:
                    matched_skills.append(skill_name)
                    break

        return list(set(matched_skills))

    def add_skill_directory(self, directory: str):
        """Add additional skills directory"""
        if os.path.exists(directory):
            existing_skills = dict(self.skills)
            temp_registry = SkillsRegistry(directory)
            self.skills.update(temp_registry.skills)
