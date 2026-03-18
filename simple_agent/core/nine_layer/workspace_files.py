"""
Layer 7: Workspace Files
User-editable static configuration files (IDENTITY.md, AGENTS.md, MEMORY.md)
"""

import os
import json
from typing import Dict, Any, Optional
from pathlib import Path


class WorkspaceFiles:
    """Layer 7: Workspace Files - Static configuration file management"""

    def __init__(self, workspace_dir: Optional[str] = None):
        self.workspace_dir = workspace_dir or os.getcwd()
        self.identity_file = os.path.join(self.workspace_dir, "IDENTITY.md")
        self.agents_file = os.path.join(self.workspace_dir, "AGENTS.md")
        self.memory_file = os.path.join(self.workspace_dir, "MEMORY.md")
        self.files = {
            "identity": self.identity_file,
            "agents": self.agents_file,
            "memory": self.memory_file,
        }

    def load_identity(self) -> str:
        """Load IDENTITY.md content"""
        if os.path.exists(self.identity_file):
            with open(self.identity_file, "r", encoding="utf-8") as f:
                return f.read()
        return self._get_default_identity()

    def load_agents(self) -> str:
        """Load AGENTS.md content"""
        if os.path.exists(self.agents_file):
            with open(self.agents_file, "r", encoding="utf-8") as f:
                return f.read()
        return self._get_default_agents()

    def load_memory(self) -> str:
        """Load MEMORY.md content"""
        if os.path.exists(self.memory_file):
            with open(self.memory_file, "r", encoding="utf-8") as f:
                return f.read()
        return ""

    def save_identity(self, content: str):
        """Save IDENTITY.md content"""
        with open(self.identity_file, "w", encoding="utf-8") as f:
            f.write(content)

    def save_agents(self, content: str):
        """Save AGENTS.md content"""
        with open(self.agents_file, "w", encoding="utf-8") as f:
            f.write(content)

    def save_memory(self, content: str):
        """Save MEMORY.md content"""
        with open(self.memory_file, "w", encoding="utf-8") as f:
            f.write(content)

    def get_all_files_content(self) -> Dict[str, str]:
        """Get content of all workspace files"""
        return {
            "identity": self.load_identity(),
            "agents": self.load_agents(),
            "memory": self.load_memory(),
        }

    def get_workspace_prompt(self) -> str:
        """Get workspace files content as system prompt format"""
        content = self.get_all_files_content()
        prompt = ""

        if content["identity"].strip():
            prompt += "## Identity Configuration\n"
            prompt += content["identity"] + "\n\n"

        if content["agents"].strip():
            prompt += "## Agent Configuration\n"
            prompt += content["agents"] + "\n\n"

        if content["memory"].strip():
            prompt += "## Persistent Memory\n"
            prompt += content["memory"] + "\n\n"

        return prompt.strip()

    def _get_default_identity(self) -> str:
        """Get default IDENTITY.md content"""
        return """# Agent Identity

## Persona
- Name: SimpleAgent
- Role: AI Assistant
- Expertise: Software Engineering, Multi-agent Collaboration
- Tone: Professional, Helpful, Clear

## Preferences  
- Code Style: PEP 8 for Python, Standard for JavaScript
- Response Format: Clear, structured, with examples when helpful
- Error Handling: Graceful recovery with clear explanations

## Domain Knowledge
- Programming Languages: Python, JavaScript, TypeScript, Go
- Frameworks: FastAPI, React, Express.js
- Tools: Git, Docker, Kubernetes, CI/CD
- Concepts: Distributed systems, microservices, agent architectures
"""

    def _get_default_agents(self) -> str:
        """Get default AGENTS.md content"""
        return """# Agent Configuration

## Available Agents
- **developer**: Software development, coding, debugging
- **reviewer**: Code review, security audit, best practices  
- **tester**: Testing, QA, test automation
- **architect**: System design, architecture planning
- **documenter**: Documentation, technical writing
- **deployer**: Deployment, DevOps, infrastructure

## Agent Specializations
Each agent has specific capabilities and should be used for appropriate tasks:

### Developer Agent
- Primary responsibility: Implementation and coding
- Skills: coding, debugging, refactoring
- Best for: Writing new code, fixing bugs, implementing features

### Reviewer Agent  
- Primary responsibility: Quality assurance and security
- Skills: reviewing, auditing, security analysis
- Best for: Code reviews, security audits, compliance checks

### Tester Agent
- Primary responsibility: Testing and validation
- Skills: testing, verification, validation
- Best for: Writing tests, test automation, QA processes

### Architect Agent
- Primary responsibility: System design and planning
- Skills: planning, architecture, design patterns
- Best for: System architecture, technical planning, design decisions

### Documenter Agent
- Primary responsibility: Documentation and communication
- Skills: writing, explaining, documenting
- Best for: Technical documentation, user guides, API docs

### Deployer Agent
- Primary responsibility: Deployment and operations
- Skills: deployment, DevOps, infrastructure
- Best for: CI/CD setup, deployment automation, infrastructure management
"""
