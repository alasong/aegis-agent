"""
Tests for flow_tracer module
"""

import pytest
from datetime import datetime
from simple_agent.core.flow_tracer import (
    FlowTracer,
    FlowEventType,
    FlowEvent,
    FlowRecord,
    flow_tracer,
    enable_flow_trace,
    disable_flow_trace,
    get_flow_summary,
)


class TestFlowEvent:
    """Test FlowEvent"""

    def test_format_basic(self):
        """Test basic event formatting"""
        event = FlowEvent(
            event_type=FlowEventType.STEP,
            timestamp=datetime.now(),
            name="Test Step",
        )
        formatted = event.format()
        assert "📍 STEP" in formatted
        assert "Test Step" in formatted

    def test_format_with_duration(self):
        """Test event with duration"""
        event = FlowEvent(
            event_type=FlowEventType.TOOL_RESULT,
            timestamp=datetime.now(),
            name="BashTool",
            duration_ms=150.5,
        )
        formatted = event.format()
        assert "(150.5ms)" in formatted

    def test_format_with_data(self):
        """Test event with data"""
        event = FlowEvent(
            event_type=FlowEventType.LLM_CALL,
            timestamp=datetime.now(),
            name="LLM调用",
            input_data="请帮我处理",
        )
        formatted = event.format(show_data=True)
        assert "IN:" in formatted
        assert "请帮我处理" in formatted

    def test_format_with_error(self):
        """Test event with error"""
        event = FlowEvent(
            event_type=FlowEventType.ERROR,
            timestamp=datetime.now(),
            name="Error",
            success=False,
        )
        formatted = event.format()
        assert "❌" in formatted


class TestFlowRecord:
    """Test FlowRecord"""

    def test_duration_calculation(self):
        """Test duration calculation"""
        record = FlowRecord(
            flow_id="test_flow",
            flow_name="Test",
            start_time=datetime.now(),
        )
        import time
        time.sleep(0.01)
        record.end_time = datetime.now()
        assert record.duration_ms > 0

    def test_to_dict(self):
        """Test serialization"""
        record = FlowRecord(
            flow_id="test_flow",
            flow_name="Test",
            start_time=datetime.now(),
        )
        data = record.to_dict()
        assert data["flow_id"] == "test_flow"
        assert data["flow_name"] == "Test"


class TestFlowTracer:
    """Test FlowTracer"""

    def test_singleton(self):
        """Test singleton pattern"""
        tracer1 = FlowTracer()
        tracer2 = FlowTracer()
        assert tracer1 is tracer2

    def test_start_end_flow(self):
        """Test start and end flow"""
        tracer = FlowTracer()
        tracer.clear()
        tracer.enabled = True
        tracer.verbose = False

        flow_id = tracer.start_flow("Test Flow", "input")
        assert flow_id.startswith("flow_")
        assert tracer._current_flow is not None

        tracer.end_flow("output", success=True)
        assert len(tracer._completed_flows) == 1

    def test_nested_flows(self):
        """Test nested flows"""
        tracer = FlowTracer()
        tracer.clear()
        tracer.enabled = True
        tracer.verbose = False

        tracer.start_flow("Outer", "outer input")
        assert tracer._indent_level == 0

        tracer.start_flow("Inner", "inner input")
        assert len(tracer._flow_stack) == 1
        assert tracer._indent_level == 1

        tracer.end_flow("inner output")
        assert tracer._indent_level == 0

        tracer.end_flow("outer output")
        assert len(tracer._completed_flows) == 2

    def test_events(self):
        """Test various event types"""
        tracer = FlowTracer()
        tracer.clear()
        tracer.enabled = True
        tracer.verbose = False

        tracer.start_flow("Test")

        tracer.step("Step 1")
        tracer.tool_call("BashTool", command="ls")
        tracer.tool_result("BashTool", "result", duration_ms=100)
        tracer.llm_call("prompt", model="gpt-4")
        tracer.llm_response("response", duration_ms=500)
        tracer.error("Test error")
        tracer.decision("Choose path", options=["A", "B"], chosen="A")
        tracer.recovery("RETRY", reason="Temporary error")

        tracer.end_flow()

        flow = tracer._completed_flows[-1]
        assert len(flow.events) == 10  # start + 8 events + end

    def test_get_summary(self):
        """Test flow summary"""
        tracer = FlowTracer()
        tracer.clear()
        tracer.enabled = True
        tracer.verbose = False

        tracer.start_flow("Test 1")
        tracer.end_flow(success=True)

        tracer.start_flow("Test 2")
        tracer.end_flow(success=False)

        summary = tracer.get_flow_summary()
        assert summary["count"] == 2
        assert summary["successful"] == 1
        assert summary["failed"] == 1

    def test_disable(self):
        """Test disabling tracer"""
        tracer = FlowTracer()
        tracer.clear()
        tracer.enabled = False

        flow_id = tracer.start_flow("Test")
        assert flow_id == ""

        tracer.enabled = True


class TestConvenienceFunctions:
    """Test convenience functions"""

    def test_enable_disable(self):
        """Test enable/disable functions"""
        disable_flow_trace()
        assert not flow_tracer.enabled

        enable_flow_trace(verbose=False)
        assert flow_tracer.enabled

    def test_get_flow_summary_func(self):
        """Test get_flow_summary function"""
        flow_tracer.clear()
        flow_tracer.enabled = True
        flow_tracer.verbose = False

        flow_tracer.start_flow("Test")
        flow_tracer.end_flow()

        summary = get_flow_summary()
        assert summary["count"] == 1