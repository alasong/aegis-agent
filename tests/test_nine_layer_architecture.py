"""
Test 9-Layer System Prompt Architecture
"""

import sys
import os

sys.path.insert(
    0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)

from simple_agent.core.nine_layer import (
    CoreInstructions,
    ToolDefinitions,
    SkillsRegistry,
    ModelAliases,
    ProtocolSpecifications,
    RuntimeInformation,
    WorkspaceFiles,
    BootstrapHookSystem,
    InboundContext,
    NineLayerSystemPrompt,
    ConversationContext,
)


def test_layer_1_core_instructions():
    """Test Layer 1: Core Instructions"""
    print("Testing Layer 1: Core Instructions...")
    core = CoreInstructions()
    prompt = core.get_system_prompt()
    assert "Core Identity" in prompt
    assert "Behavioral Rules" in prompt
    assert "Capabilities" in prompt
    print("✓ Layer 1 passed")


def test_layer_2_tool_definitions():
    """Test Layer 2: Tool Definitions"""
    print("Testing Layer 2: Tool Definitions...")
    tools = ToolDefinitions()
    assert len(tools.get_all_tools()) > 0
    assert tools.get_tool("execute_shell") is not None
    openai_tools = tools.get_openai_tools()
    assert len(openai_tools) > 0
    print("✓ Layer 2 passed")


def test_layer_3_skills_registry():
    """Test Layer 3: Skills Registry"""
    print("Testing Layer 3: Skills Registry...")
    skills = SkillsRegistry()
    assert len(skills.get_all_skills()) > 0
    capabilities = skills.get_all_capabilities()
    assert len(capabilities) > 0
    print("✓ Layer 3 passed")


def test_layer_4_model_aliases():
    """Test Layer 4: Model Aliases"""
    print("Testing Layer 4: Model Aliases...")
    aliases = ModelAliases()
    assert aliases.get_model_id("gpt4") == "openai/gpt-4o"
    assert aliases.get_model_id("claude") == "anthropic/claude-opus-4-5"
    assert aliases.resolve_model("gpt4") == "openai/gpt-4o"
    assert aliases.resolve_model("unknown_model") == "unknown_model"
    print("✓ Layer 4 passed")


def test_layer_5_protocol_specifications():
    """Test Layer 5: Protocol Specifications"""
    print("Testing Layer 5: Protocol Specifications...")
    protocols = ProtocolSpecifications()

    # Test silent reply
    thinking = protocols.silent_reply.wrap_thinking("Internal reasoning")
    assert protocols.silent_reply.is_silent_reply(thinking)

    # Test heartbeat
    heartbeat = protocols.heartbeat.create_heartbeat("test_op", "50%", "working")
    assert protocols.heartbeat.is_heartbeat(heartbeat)

    # Test reply tags
    action = protocols.reply_tags.wrap_action("test_action", "test_result")
    assert protocols.reply_tags.is_tagged_reply(action)

    print("✓ Layer 5 passed")


def test_layer_6_runtime_information():
    """Test Layer 6: Runtime Information"""
    print("Testing Layer 6: Runtime Information...")
    runtime = RuntimeInformation()
    context = runtime.get_runtime_context()
    assert "current_time" in context
    assert "os_info" in context
    assert "working_directory" in context
    prompt = runtime.get_runtime_prompt()
    assert "Runtime Information" in prompt
    print("✓ Layer 6 passed")


def test_layer_7_workspace_files():
    """Test Layer 7: Workspace Files"""
    print("Testing Layer 7: Workspace Files...")
    import tempfile

    with tempfile.TemporaryDirectory() as tmpdir:
        workspace = WorkspaceFiles(tmpdir)
        identity = workspace.load_identity()
        assert "Agent Identity" in identity or "SimpleAgent" in identity
        agents = workspace.load_agents()
        assert "Available Agents" in agents or "developer" in agents
    print("✓ Layer 7 passed")


def test_layer_8_bootstrap_hook_system():
    """Test Layer 8: Bootstrap Hook System"""
    print("Testing Layer 8: Bootstrap Hook System...")
    import tempfile

    with tempfile.TemporaryDirectory() as tmpdir:
        hooks = BootstrapHookSystem(tmpdir)
        assert len(hooks.get_all_hooks()) > 0
        context = {"test": "context"}
        result = hooks.execute_all_hooks(context)
    print("✓ Layer 8 passed")


def test_layer_9_inbound_context():
    """Test Layer 9: Inbound Context"""
    print("Testing Layer 9: Inbound Context...")
    inbound = InboundContext()
    conv_context = ConversationContext(
        messages=[{"role": "user", "content": "test"}],
        current_turn=1,
        shared_files=[],
        clipboard_content=None,
        tool_results=[],
    )
    inbound.set_conversation_context(conv_context)
    prompt = inbound.get_inbound_prompt()
    assert "Current Conversation Context" in prompt
    print("✓ Layer 9 passed")


def test_nine_layer_system_prompt():
    """Test complete 9-layer system prompt"""
    print("Testing complete 9-layer system prompt...")
    system = NineLayerSystemPrompt()
    prompt = system.build_system_prompt()

    # Check all layers are present
    assert "Core Identity" in prompt
    assert "Tool Definitions" in prompt
    assert "Skills Registry" in prompt
    assert "Model Aliases" in prompt
    assert "Protocol Specifications" in prompt
    assert "Runtime Information" in prompt

    print("✓ Complete system prompt passed")
    print(f"\nGenerated prompt length: {len(prompt)} characters")


def main():
    """Run all tests"""
    print("=" * 60)
    print("Testing 9-Layer System Prompt Architecture")
    print("=" * 60)

    test_layer_1_core_instructions()
    test_layer_2_tool_definitions()
    test_layer_3_skills_registry()
    test_layer_4_model_aliases()
    test_layer_5_protocol_specifications()
    test_layer_6_runtime_information()
    test_layer_7_workspace_files()
    test_layer_8_bootstrap_hook_system()
    test_layer_9_inbound_context()
    test_nine_layer_system_prompt()

    print("=" * 60)
    print("All tests passed! ✓")
    print("=" * 60)


if __name__ == "__main__":
    main()
