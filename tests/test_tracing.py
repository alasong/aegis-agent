from simple_agent.core.debug import (
    DebugTracer,
    TraceEventType,
    create_debug_tracer
)


def test_create_debug_tracer_with_default_configuration():
    tracer = create_debug_tracer()
    
    assert tracer is not None
    assert tracer.enabled is False
    assert len(tracer.events) == 0


def test_trace_event_recording():
    tracer = DebugTracer(enabled=True)
    
    tracer.trace(
        TraceEventType.AGENT_START,
        "test_agent",
        "Starting agent execution",
        {"param": "value"},
        "task_123"
    )
    
    assert len(tracer.events) == 1
    event = tracer.events[0]
    
    assert event.event_type == TraceEventType.AGENT_START
    assert event.source == "test_agent"
    assert event.message == "Starting agent execution"
    assert event.data == {"param": "value"}
    assert event.task_id == "task_123"


def test_trace_with_timer():
    tracer = DebugTracer(enabled=True)
    
    tracer.trace_with_timer(
        TraceEventType.TOOL_CALL,
        "test_tool",
        "Calling external API",
        {"api": "example"},
        "task_456"
    )
    
    assert len(tracer.events) == 1
    event = tracer.events[0]
    
    assert event.event_type == TraceEventType.TOOL_CALL
    assert event.duration_ms is not None


def test_event_filtering():
    tracer = DebugTracer(enabled=True)
    
    tracer.trace(TraceEventType.AGENT_START, "agent1", "Start", None, "task1")
    tracer.trace(TraceEventType.AGENT_END, "agent1", "End", None, "task1")
    tracer.trace(TraceEventType.TOOL_CALL, "tool1", "Call", None, "task2")
    
    agent_events = tracer.get_events(event_types=[TraceEventType.AGENT_START, TraceEventType.AGENT_END])
    assert len(agent_events) == 2
    
    agent1_events = tracer.get_events(source_filter="agent1")
    assert len(agent1_events) == 2
    
    task1_events = tracer.get_events(task_id="task1")
    assert len(task1_events) == 2


def test_timer_functionality():
    tracer = DebugTracer(enabled=True)
    
    tracer.start_timer("test_timer")
    import time
    time.sleep(0.01)
    duration = tracer.stop_timer("test_timer")
    
    assert duration >= 10.0


def test_export_events():
    tracer = DebugTracer(enabled=True)
    
    tracer.trace(TraceEventType.CUSTOM, "test_source", "test message", {"key": "value"}, "test_task")
    
    exported = tracer.export_events()
    
    assert isinstance(exported, str)
    assert "custom" in exported
    assert "test_source" in exported
    assert "test message" in exported
    assert "test_task" in exported


def test_enable_disable():
    tracer = DebugTracer(enabled=False)
    
    tracer.trace(TraceEventType.AGENT_START, "test", "message", None, "task")
    assert len(tracer.events) == 0
    
    tracer.enable()
    tracer.trace(TraceEventType.AGENT_START, "test", "message", None, "task")
    assert len(tracer.events) == 1
    
    tracer.disable()
    tracer.trace(TraceEventType.AGENT_END, "test", "message", None, "task")
    assert len(tracer.events) == 1


def test_clear_events():
    tracer = DebugTracer(enabled=True)
    
    tracer.trace(TraceEventType.AGENT_START, "test", "message", None, "task")
    tracer.trace(TraceEventType.AGENT_END, "test", "message", None, "task")
    
    assert len(tracer.events) == 2
    
    tracer.clear_events()
    
    assert len(tracer.events) == 0