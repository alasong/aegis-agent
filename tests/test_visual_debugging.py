#!/usr/bin/env python3

import unittest
from simple_agent.core.debug import DebugTracer, TraceEventType, get_debug_summary

class TestVisualDebugging(unittest.TestCase):
    
    def test_debug_tracer_functionality(self):
        """Test debug tracer functionality"""
        tracer = DebugTracer(enabled=True)
        
        # Add some events
        tracer.trace(TraceEventType.AGENT_START, "test_agent", "Agent started")
        tracer.trace(TraceEventType.TOOL_CALL, "bash_tool", "Executing command", {"command": "ls -la"})
        tracer.trace(TraceEventType.AGENT_END, "test_agent", "Agent completed")
        
        # Get all events
        events = tracer.get_events()
        self.assertEqual(len(events), 3)
        
        # Get specific event type
        tool_events = tracer.get_events(event_types=[TraceEventType.TOOL_CALL])
        self.assertEqual(len(tool_events), 1)
        self.assertEqual(tool_events[0].event_type, TraceEventType.TOOL_CALL)
        self.assertEqual(tool_events[0].source, "bash_tool")
        
        # Export to JSON
        json_data = tracer.export_events()
        self.assertIn("agent_start", json_data)
        self.assertIn("tool_call", json_data)
        self.assertIn("agent_end", json_data)

if __name__ == '__main__':
    unittest.main()