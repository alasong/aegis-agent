"""
业务流程跟踪器 - 提供完整的业务处理流程可视化

Usage:
    from simple_agent.core.flow_tracer import flow_tracer, FlowEventType

    # 开始流程
    flow_tracer.start_flow("用户请求处理", user_input)

    # 记录步骤
    flow_tracer.step("LLM调用", input=prompt, output=response)
    flow_tracer.tool_call("BashTool", command="ls -la", result="...")

    # 结束流程
    flow_tracer.end_flow(result, success=True)

    # 打印流程
    flow_tracer.print_flow()
"""

import time
import threading
from datetime import datetime
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, field
from enum import Enum
import json


class FlowEventType(Enum):
    """流程事件类型"""
    FLOW_START = "🚀 FLOW_START"
    FLOW_END = "🏁 FLOW_END"
    STEP = "📍 STEP"
    TOOL_CALL = "🔧 TOOL_CALL"
    TOOL_RESULT = "✅ TOOL_RESULT"
    LLM_CALL = "🧠 LLM_CALL"
    LLM_RESPONSE = "💭 LLM_RESPONSE"
    AGENT_START = "🤖 AGENT_START"
    AGENT_END = "🎯 AGENT_END"
    WORKFLOW_START = "📋 WORKFLOW_START"
    WORKFLOW_STEP = "⚡ WORKFLOW_STEP"
    WORKFLOW_END = "✓ WORKFLOW_END"
    ERROR = "❌ ERROR"
    DECISION = "🔀 DECISION"
    MEMORY_UPDATE = "📝 MEMORY_UPDATE"
    RECOVERY = "🔄 RECOVERY"


@dataclass
class FlowEvent:
    """流程事件"""
    event_type: FlowEventType
    timestamp: datetime
    name: str
    duration_ms: Optional[float] = None
    input_data: Optional[str] = None
    output_data: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    indent_level: int = 0
    success: bool = True

    def format(self, show_data: bool = False) -> str:
        """格式化事件"""
        indent = "  " * self.indent_level
        timestamp = self.timestamp.strftime("%H:%M:%S.%f")[:-3]

        parts = [f"{indent}{self.event_type.value} [{timestamp}] {self.name}"]

        if self.duration_ms is not None:
            parts[0] += f" ({self.duration_ms:.1f}ms)"

        if not self.success:
            parts[0] += " ❌"

        if show_data and self.input_data:
            input_preview = self.input_data[:100] + "..." if len(self.input_data) > 100 else self.input_data
            parts.append(f"{indent}  IN: {input_preview}")

        if show_data and self.output_data:
            output_preview = self.output_data[:100] + "..." if len(self.output_data) > 100 else self.output_data
            parts.append(f"{indent}  OUT: {output_preview}")

        if self.metadata:
            for key, value in self.metadata.items():
                parts.append(f"{indent}  {key}: {value}")

        return "\n".join(parts)


@dataclass
class FlowRecord:
    """流程记录"""
    flow_id: str
    flow_name: str
    start_time: datetime
    end_time: Optional[datetime] = None
    events: List[FlowEvent] = field(default_factory=list)
    input_data: str = ""
    output_data: str = ""
    success: bool = True
    error: Optional[str] = None

    @property
    def duration_ms(self) -> float:
        if self.end_time:
            return (self.end_time - self.start_time).total_seconds() * 1000
        return 0

    def to_dict(self) -> Dict:
        return {
            "flow_id": self.flow_id,
            "flow_name": self.flow_name,
            "start_time": self.start_time.isoformat(),
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "duration_ms": self.duration_ms,
            "success": self.success,
            "error": self.error,
            "event_count": len(self.events),
        }


class FlowTracer:
    """
    业务流程跟踪器

    提供完整的业务处理流程可视化，包括：
    - Agent 执行流程
    - LLM 调用追踪
    - 工具调用追踪
    - 工作流步骤追踪
    - 错误和恢复追踪
    """

    _instance: Optional['FlowTracer'] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init()
        return cls._instance

    def _init(self):
        self._enabled = True
        self._verbose = False
        self._show_data = True
        self._current_flow: Optional[FlowRecord] = None
        self._flow_stack: List[FlowRecord] = []
        self._completed_flows: List[FlowRecord] = []
        self._timers: Dict[str, float] = {}
        self._indent_level = 0
        self._lock = threading.Lock()
        self._flow_counter = 0

    @property
    def enabled(self) -> bool:
        return self._enabled

    @enabled.setter
    def enabled(self, value: bool):
        self._enabled = value

    @property
    def verbose(self) -> bool:
        return self._verbose

    @verbose.setter
    def verbose(self, value: bool):
        self._verbose = value

    # ==================== 流程控制 ====================

    def start_flow(self, name: str, input_data: str = "") -> str:
        """开始新的流程"""
        if not self._enabled:
            return ""

        with self._lock:
            self._flow_counter += 1
            flow_id = f"flow_{self._flow_counter}_{int(time.time() * 1000)}"

            flow = FlowRecord(
                flow_id=flow_id,
                flow_name=name,
                start_time=datetime.now(),
                input_data=input_data,
            )

            # 如果有正在进行的流程，压入栈
            if self._current_flow:
                self._flow_stack.append(self._current_flow)

            self._current_flow = flow
            self._indent_level = len(self._flow_stack)

            # 添加开始事件
            event = FlowEvent(
                event_type=FlowEventType.FLOW_START,
                timestamp=flow.start_time,
                name=name,
                indent_level=self._indent_level,
                input_data=input_data[:200] if input_data else None,
            )
            flow.events.append(event)

            if self._verbose:
                print(event.format(self._show_data))

            return flow_id

    def end_flow(self, output_data: str = "", success: bool = True, error: str = None) -> None:
        """结束当前流程"""
        if not self._enabled or not self._current_flow:
            return

        with self._lock:
            flow = self._current_flow
            flow.end_time = datetime.now()
            flow.output_data = output_data
            flow.success = success
            flow.error = error

            # 添加结束事件
            event = FlowEvent(
                event_type=FlowEventType.FLOW_END,
                timestamp=flow.end_time,
                name=flow.flow_name,
                duration_ms=flow.duration_ms,
                indent_level=self._indent_level,
                success=success,
                output_data=output_data[:200] if output_data else None,
            )
            flow.events.append(event)

            if self._verbose:
                print(event.format(self._show_data))

            self._completed_flows.append(flow)

            # 恢复上一个流程
            if self._flow_stack:
                self._current_flow = self._flow_stack.pop()
                self._indent_level = len(self._flow_stack)
            else:
                self._current_flow = None
                self._indent_level = 0

    # ==================== 事件记录 ====================

    def step(self, name: str, input_data: str = None, output_data: str = None,
             duration_ms: float = None, **metadata) -> None:
        """记录步骤"""
        self._add_event(
            FlowEventType.STEP,
            name,
            input_data=input_data,
            output_data=output_data,
            duration_ms=duration_ms,
            metadata=metadata,
        )

    def tool_call(self, tool_name: str, **params) -> None:
        """记录工具调用"""
        self._add_event(
            FlowEventType.TOOL_CALL,
            tool_name,
            metadata=params,
        )

    def tool_result(self, tool_name: str, result: str, success: bool = True,
                    duration_ms: float = None) -> None:
        """记录工具结果"""
        self._add_event(
            FlowEventType.TOOL_RESULT,
            tool_name,
            output_data=result,
            duration_ms=duration_ms,
            success=success,
        )

    def llm_call(self, prompt: str = None, model: str = None) -> None:
        """记录 LLM 调用"""
        metadata = {}
        if model:
            metadata["model"] = model
        self._add_event(
            FlowEventType.LLM_CALL,
            "LLM调用",
            input_data=prompt,
            metadata=metadata,
        )

    def llm_response(self, response: str, duration_ms: float = None) -> None:
        """记录 LLM 响应"""
        self._add_event(
            FlowEventType.LLM_RESPONSE,
            "LLM响应",
            output_data=response,
            duration_ms=duration_ms,
        )

    def agent_start(self, agent_name: str, task: str = None) -> None:
        """记录 Agent 开始"""
        self._add_event(
            FlowEventType.AGENT_START,
            agent_name,
            input_data=task,
        )

    def agent_end(self, agent_name: str, result: str = None,
                  success: bool = True, duration_ms: float = None) -> None:
        """记录 Agent 结束"""
        self._add_event(
            FlowEventType.AGENT_END,
            agent_name,
            output_data=result,
            duration_ms=duration_ms,
            success=success,
        )

    def workflow_start(self, workflow_name: str, description: str = None) -> None:
        """记录工作流开始"""
        self._add_event(
            FlowEventType.WORKFLOW_START,
            workflow_name,
            metadata={"description": description} if description else None,
        )

    def workflow_step(self, step_name: str, agent: str = None,
                      status: str = None) -> None:
        """记录工作流步骤"""
        metadata = {}
        if agent:
            metadata["agent"] = agent
        if status:
            metadata["status"] = status
        self._add_event(
            FlowEventType.WORKFLOW_STEP,
            step_name,
            metadata=metadata,
        )

    def error(self, error_msg: str, error_type: str = None) -> None:
        """记录错误"""
        metadata = {}
        if error_type:
            metadata["type"] = error_type
        self._add_event(
            FlowEventType.ERROR,
            error_msg,
            success=False,
            metadata=metadata,
        )

    def decision(self, decision: str, options: List[str] = None,
                 chosen: str = None) -> None:
        """记录决策点"""
        metadata = {}
        if options:
            metadata["options"] = options
        if chosen:
            metadata["chosen"] = chosen
        self._add_event(
            FlowEventType.DECISION,
            decision,
            metadata=metadata,
        )

    def recovery(self, strategy: str, reason: str = None) -> None:
        """记录恢复操作"""
        metadata = {}
        if reason:
            metadata["reason"] = reason
        self._add_event(
            FlowEventType.RECOVERY,
            f"恢复: {strategy}",
            metadata=metadata,
        )

    # ==================== 内部方法 ====================

    def _add_event(self, event_type: FlowEventType, name: str,
                   input_data: str = None, output_data: str = None,
                   duration_ms: float = None, success: bool = True,
                   metadata: Dict = None) -> None:
        """添加事件"""
        if not self._enabled or not self._current_flow:
            return

        event = FlowEvent(
            event_type=event_type,
            timestamp=datetime.now(),
            name=name,
            duration_ms=duration_ms,
            input_data=input_data,
            output_data=output_data,
            metadata=metadata or {},
            indent_level=self._indent_level + 1,
            success=success,
        )

        self._current_flow.events.append(event)

        if self._verbose:
            print(event.format(self._show_data))

    # ==================== 报告输出 ====================

    def print_flow(self, flow_id: str = None) -> None:
        """打印流程"""
        if flow_id:
            flow = next((f for f in self._completed_flows if f.flow_id == flow_id), None)
        else:
            flow = self._current_flow or (self._completed_flows[-1] if self._completed_flows else None)

        if not flow:
            print("没有可打印的流程记录")
            return

        print("\n" + "=" * 70)
        print(f"📋 业务流程报告: {flow.flow_name}")
        print("=" * 70)
        print(f"ID: {flow.flow_id}")
        print(f"开始: {flow.start_time.strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]}")
        if flow.end_time:
            print(f"结束: {flow.end_time.strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]}")
            print(f"耗时: {flow.duration_ms:.1f}ms")
        print(f"状态: {'✅ 成功' if flow.success else '❌ 失败'}")
        print("-" * 70)
        print("\n📍 执行流程:\n")

        for event in flow.events:
            print(event.format(self._show_data))

        print("\n" + "=" * 70)

    def get_flow_summary(self) -> Dict:
        """获取流程摘要"""
        if not self._current_flow and not self._completed_flows:
            return {"count": 0}

        flows = self._completed_flows + ([self._current_flow] if self._current_flow else [])

        total_events = sum(len(f.events) for f in flows)
        successful = sum(1 for f in flows if f.success)

        return {
            "count": len(flows),
            "successful": successful,
            "failed": len(flows) - successful,
            "total_events": total_events,
            "flows": [f.to_dict() for f in flows],
        }

    def export_flow(self, flow_id: str = None) -> str:
        """导出流程为 JSON"""
        if flow_id:
            flow = next((f for f in self._completed_flows if f.flow_id == flow_id), None)
        else:
            flow = self._current_flow or (self._completed_flows[-1] if self._completed_flows else None)

        if not flow:
            return "{}"

        events = []
        for e in flow.events:
            events.append({
                "type": e.event_type.value,
                "timestamp": e.timestamp.isoformat(),
                "name": e.name,
                "duration_ms": e.duration_ms,
                "success": e.success,
                "input": e.input_data[:500] if e.input_data else None,
                "output": e.output_data[:500] if e.output_data else None,
                "metadata": e.metadata,
            })

        return json.dumps({
            "flow": flow.to_dict(),
            "events": events,
        }, ensure_ascii=False, indent=2)

    def clear(self) -> None:
        """清空所有记录"""
        with self._lock:
            self._current_flow = None
            self._flow_stack.clear()
            self._completed_flows.clear()
            self._timers.clear()
            self._indent_level = 0

    def enable(self) -> None:
        """启用跟踪"""
        self._enabled = True

    def disable(self) -> None:
        """禁用跟踪"""
        self._enabled = False


# 全局实例
flow_tracer = FlowTracer()


# ==================== 便捷函数 ====================

def enable_flow_trace(verbose: bool = True, show_data: bool = True) -> None:
    """启用流程跟踪"""
    flow_tracer.enabled = True
    flow_tracer.verbose = verbose
    flow_tracer._show_data = show_data


def disable_flow_trace() -> None:
    """禁用流程跟踪"""
    flow_tracer.enabled = False


def print_current_flow() -> None:
    """打印当前流程"""
    flow_tracer.print_flow()


def get_flow_summary() -> Dict:
    """获取流程摘要"""
    return flow_tracer.get_flow_summary()