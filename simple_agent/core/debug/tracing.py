from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any, Dict, Optional
import json
import threading
import time


class TraceEventType(Enum):
    AGENT_START = "agent_start"
    AGENT_END = "agent_end"
    TOOL_CALL = "tool_call"
    TOOL_RESULT = "tool_result"
    MEMORY_UPDATE = "memory_update"
    TASK_ASSIGNED = "task_assigned"
    TASK_COMPLETED = "task_completed"
    ERROR_OCCURRED = "error_occurred"
    CUSTOM = "custom"


@dataclass
class TraceEvent:
    event_type: TraceEventType
    timestamp: datetime
    source: str
    message: str
    data: Optional[Dict[str, Any]] = None
    task_id: Optional[str] = None
    duration_ms: Optional[float] = None


class DebugTracer:
    def __init__(self, enabled: bool = False):
        self.enabled = enabled
        self.events = []
        self.start_times = {}
        self.lock = threading.Lock()
    
    def trace(self, 
              event_type: TraceEventType, 
              source: str, 
              message: str, 
              data: Optional[Dict[str, Any]] = None,
              task_id: Optional[str] = None) -> None:
        if not self.enabled:
            return
        
        with self.lock:
            event = TraceEvent(
                event_type=event_type,
                timestamp=datetime.now(),
                source=source,
                message=message,
                data=data,
                task_id=task_id
            )
            self.events.append(event)
    
    def start_timer(self, timer_id: str) -> None:
        if not self.enabled:
            return
        
        self.start_times[timer_id] = time.time()
    
    def stop_timer(self, timer_id: str) -> float:
        if not self.enabled:
            return 0.0
        
        if timer_id in self.start_times:
            duration = (time.time() - self.start_times[timer_id]) * 1000
            del self.start_times[timer_id]
            return duration
        return 0.0
    
    def trace_with_timer(self, 
                         event_type: TraceEventType, 
                         source: str, 
                         message: str, 
                         data: Optional[Dict[str, Any]] = None,
                         task_id: Optional[str] = None) -> None:
        if not self.enabled:
            return
        
        timer_id = f"{event_type.value}_{source}_{task_id or 'none'}_{len(self.events)}"
        self.start_timer(timer_id)
        
        self.trace(event_type, source, message, data, task_id)
        
        duration = self.stop_timer(timer_id)
        
        if self.events:
            self.events[-1].duration_ms = duration
    
    def get_events(self, 
                   event_types: Optional[list] = None, 
                   source_filter: Optional[str] = None,
                   task_id: Optional[str] = None) -> list:
        filtered_events = self.events
        
        if event_types:
            filtered_events = [e for e in filtered_events if e.event_type in event_types]
        
        if source_filter:
            filtered_events = [e for e in filtered_events if source_filter in e.source]
        
        if task_id:
            filtered_events = [e for e in filtered_events if e.task_id == task_id]
        
        return filtered_events
    
    def clear_events(self) -> None:
        with self.lock:
            self.events.clear()
            self.start_times.clear()
    
    def export_events(self) -> str:
        events_data = []
        for event in self.events:
            event_dict = {
                'event_type': event.event_type.value,
                'timestamp': event.timestamp.isoformat(),
                'source': event.source,
                'message': event.message,
                'data': event.data,
                'task_id': event.task_id,
                'duration_ms': event.duration_ms
            }
            events_data.append(event_dict)
        
        return json.dumps(events_data, ensure_ascii=False, indent=2)
    
    def enable(self) -> None:
        self.enabled = True
    
    def disable(self) -> None:
        self.enabled = False


def create_debug_tracer(enabled: bool = False) -> DebugTracer:
    return DebugTracer(enabled)