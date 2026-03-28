from fastapi import APIRouter, Depends, HTTPException
from typing import Optional, List, Dict, Any
from datetime import datetime

from .auth import verify_api_key
from simple_agent.core.debug import tracker

router = APIRouter()

@router.get("/debug/trace")
async def get_debug_trace(
    api_key: str = Depends(verify_api_key),
    event_types: Optional[str] = None,
    source_filter: Optional[str] = None,
    task_id: Optional[str] = None
):
    """
    获取调试追踪数据
    
    Args:
        event_types: 逗号分隔的事件类型列表
        source_filter: 来源过滤器
        task_id: 任务ID过滤器
        
    Returns:
        调试事件列表
    """
    if not tracker.enabled:
        raise HTTPException(status_code=400, detail="调试未启用")
    
    # 解析事件类型
    event_type_list = None
    if event_types:
        from simple_agent.core.debug import TraceEventType
        event_type_list = []
        for et in event_types.split(','):
            try:
                event_type_list.append(TraceEventType(et.strip()))
            except ValueError:
                continue
    
    # 获取过滤后的事件
    events = tracker.get_events(
        event_types=event_type_list,
        source_filter=source_filter,
        task_id=task_id
    )
    
    # 转换为字典格式
    events_data = []
    for event in events:
        event_dict = {
            "event_type": event.event_type.value,
            "timestamp": event.timestamp.isoformat(),
            "source": event.source,
            "message": event.message,
            "data": event.data,
            "task_id": event.task_id,
            "duration_ms": event.duration_ms
        }
        events_data.append(event_dict)
    
    return {"events": events_data}

@router.post("/debug/enable")
async def enable_debug(
    api_key: str = Depends(verify_api_key)
):
    """启用调试"""
    from simple_agent.core.debug import enable_debug
    enable_debug()
    return {"status": "debug_enabled"}

@router.post("/debug/disable")
async def disable_debug(
    api_key: str = Depends(verify_api_key)
):
    """禁用调试"""
    from simple_agent.core.debug import disable_debug
    disable_debug()
    return {"status": "debug_disabled"}

@router.get("/debug/status")
async def get_debug_status(
    api_key: str = Depends(verify_api_key)
):
    """获取调试状态"""
    return {"enabled": tracker.enabled}

@router.get("/debug/summary")
async def get_debug_summary(
    api_key: str = Depends(verify_api_key)
):
    """获取调试摘要"""
    if not tracker.enabled:
        return {"total_events": 0, "event_types": {}, "sources": [], "tasks": []}
    
    return tracker.get_trace_summary()