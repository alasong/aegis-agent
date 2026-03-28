"""
API Routes - API 路由定义

定义所有 HTTP API 端点
"""

import asyncio
import os
import threading
import uuid
import json
from datetime import datetime
from typing import Dict, Any, Optional

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Query, Header
from fastapi.responses import JSONResponse, StreamingResponse

from .models import (
    TaskStatus,
    AgentRunRequest,
    AgentRunResponse,
    TaskStatusResponse,
    WorkflowExecuteRequest,
    WorkflowExecuteResponse,
    MetricsResponse,
    AgentListResponse,
    AgentInfo,
    WorkflowListResponse,
    WorkflowInfo,
    APIError,
    HealthResponse,
    ScheduleType,
    CreateScheduledTaskRequest,
    ScheduledTaskInfo,
    ScheduledTaskListResponse,
    # 会话管理
    CreateSessionRequest,
    SessionInfo,
    SessionListResponse,
    SwitchSessionRequest,
    SetAliasRequest,
    PromoteSessionRequest,
    SessionHistoryResponse,
)
from .auth import get_auth, APIAuth
from .usage_tracker import get_tracker


# 路由器
router = APIRouter(prefix="/api/v1")

# 任务存储（生产环境应使用 Redis/数据库）
_tasks: Dict[str, Dict[str, Any]] = {}

# 服务启动时间
_start_time = datetime.now()


# ============================================================================
# 依赖注入
# ============================================================================

def verify_api_key(x_api_key: str = Header(None, alias="X-API-Key")):
    """验证 API Key"""
    auth = get_auth()
    is_valid, error_msg = auth.validate_key(x_api_key)
    if not is_valid:
        raise HTTPException(status_code=401, detail=error_msg)
    return x_api_key


def get_task(task_id: str) -> Dict[str, Any]:
    """获取任务"""
    if task_id not in _tasks:
        raise HTTPException(status_code=404, detail=f"任务不存在：{task_id}")
    return _tasks[task_id]


# ============================================================================
# 健康检查
# ============================================================================

@router.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check():
    """健康检查"""
    uptime = (datetime.now() - _start_time).total_seconds()
    return HealthResponse(
        status="healthy",
        version="1.0.0",
        uptime=uptime
    )


# ============================================================================
# Agent 相关
# ============================================================================

@router.post(
    "/session/{session_id}/task",
    tags=["Session"]
)
async def execute_session_task(
    session_id: str,
    agent_name: str = Query(..., description="Agent 名称"),
    input_text: str = Query(..., alias="input", description="输入内容"),
    config: Optional[str] = Query(None, description="配置（JSON 格式）"),
):
    """
    在指定 Session 中执行任务（推荐入口）

    自动绑定 Session 上下文，恢复/保存记忆。
    """
    from simple_agent.swarm.task_coordinator import get_coordinator

    # 解析配置
    parsed_config = {}
    if config:
        try:
            parsed_config = json.loads(config)
        except json.JSONDecodeError:
            pass

    coordinator = get_coordinator()

    # 同步执行（在后台线程）
    def run_task():
        return coordinator.execute(
            input_text=input_text,
            session_id=session_id,
            agent_name=agent_name,
            config=parsed_config,
            verbose=parsed_config.get("verbose", True),
            debug=parsed_config.get("debug", False),
            timeout=parsed_config.get("timeout", 300),
        )

    result_container = {"result": None}
    thread = threading.Thread(target=lambda: result_container.update({"result": run_task()}))
    thread.start()
    thread.join(timeout=parsed_config.get("timeout", 300) + 10)

    result = result_container.get("result")
    if result:
        return {
            "task_id": result.task_id,
            "status": result.status.value,
            "output": result.output,
            "error": result.error,
            "session_id": result.session_id,
            "execution_time": result.execution_time,
        }
    else:
        return {"error": "任务执行超时"}


@router.post(
    "/agent/run",
    response_model=AgentRunResponse,
    tags=["Agent"]
)
async def run_agent(
    request: AgentRunRequest,
    background_tasks: BackgroundTasks,
    api_key: str = Depends(verify_api_key)
):
    """
    运行单个 Agent

    - **agent_name**: Agent 名称（如 developer, tester）
    - **input**: 输入内容/任务描述
    - **config**: 可选配置（timeout, debug 等）
    """
    task_id = str(uuid.uuid4())

    # 创建任务记录
    _tasks[task_id] = {
        "task_id": task_id,
        "type": "agent",
        "agent_name": request.agent_name,
        "input": request.input,
        "config": request.config,
        "instance_id": request.instance_id,
        "status": TaskStatus.PENDING,
        "output": None,
        "files": [],
        "error": None,
        "created_at": datetime.now(),
        "started_at": None,
        "completed_at": None,
    }

    # 启动后台任务
    background_tasks.add_task(_execute_agent_task, task_id)

    return AgentRunResponse(
        task_id=task_id,
        status=TaskStatus.RUNNING,
        message="任务已提交，正在处理中"
    )


@router.get(
    "/agent/stream",
    tags=["Agent"]
)
async def stream_agent(
    agent_name: str = Query(..., description="Agent 名称"),
    input_text: str = Query(..., alias="input", description="输入内容"),
    config: Optional[str] = Query(None, description="配置（JSON 格式）"),
):
    """
    流式运行 Agent（SSE）

    返回 Server-Sent Events 流，格式：
    - data: {"type": "output", "content": "..."}  - 输出内容
    - data: {"type": "error", "message": "..."}   - 错误信息
    - data: {"type": "done", "task_id": "..."}    - 完成
    """
    import queue

    # 解析配置
    parsed_config = {}
    if config:
        try:
            parsed_config = json.loads(config)
        except json.JSONDecodeError:
            parsed_config = {}

    # 创建输出队列
    output_queue = queue.Queue()
    task_id = str(uuid.uuid4())

    def run_agent_thread():
        """在线程中运行 Agent（支持 Session 记忆）"""
        try:
            from simple_agent.builtin_agents import create_builtin_agent
            from simple_agent.core.llm import OpenAILLM
            from simple_agent.services.session_output import get_session_output_manager

            print(f"[SSE] 创建 Agent: {agent_name}")
            agent = create_builtin_agent(agent_name, OpenAILLM())

            # === 使用 ContextManager 管理上下文 ===
            from simple_agent.core.context_space import ContextManager
            context_manager = ContextManager()

            # 获取会话上下文（自动关联用户）
            session_manager = get_session_output_manager()
            current_session = session_manager.get_current_session()

            session_id = current_session.session_id if current_session else f"temp_{task_id}"
            user_id = current_session.metadata.get("user_id") if current_session else None

            # 构建完整上下文
            full_context = context_manager.build_agent_context(
                user_id=user_id,
                session_id=session_id,
                task_id=task_id
            )

            # 注入上下文到 Agent
            if full_context.get("flat") and hasattr(agent, "memory"):
                flat = full_context["flat"]
                context_parts = []
                if flat.get("date"):
                    context_parts.append(f"当前日期：{flat.get('date')} {flat.get('weekday', '')}")
                if flat.get("location"):
                    context_parts.append(f"当前位置：{flat.get('location')}")
                if flat.get("language"):
                    context_parts.append(f"用户语言：{flat.get('language')}")

                if context_parts:
                    context_str = "== 当前上下文 ==\n" + "\n".join(context_parts) + "\n== 上下文结束 =="
                    agent.memory.add_context(context_str)
                    print(f"[SSE] 上下文注入: {context_str[:50]}...")

            # 恢复 session 记忆（如果有的话）
            if current_session and current_session.memory and hasattr(agent, "memory"):
                # 跳过第一条（上下文已注入），恢复对话历史
                for msg in current_session.memory[1:]:
                    agent.memory.messages.append(msg)

            # 执行
            print(f"[SSE] 执行任务: {input_text[:50]}...")
            agent.reset_llm_call_count()  # 重置计数器
            result = agent.run(
                input_text,
                verbose=parsed_config.get("verbose", True),
                debug=parsed_config.get("debug", False),
                auto_inject_context=True,  # 自动注入时间、位置上下文
            )
            llm_calls = agent.get_llm_call_count()  # 获取 LLM 调用次数
            print(f"[SSE] 任务完成: {result[:100] if result else 'None'}... (LLM 调用: {llm_calls} 次)")

            # === Session 记忆保存 ===
            if current_session:
                if hasattr(agent, "memory") and hasattr(agent.memory, "messages"):
                    session_manager.save_memory(agent.memory.messages)
                session_manager.save_output(task_id, input_text, result)

            output_queue.put(("done", result, llm_calls))
        except Exception as e:
            import traceback
            print(f"[SSE] 错误: {e}")
            traceback.print_exc()
            output_queue.put(("error", str(e), 0))  # error with 0 llm_calls

    # 启动线程
    thread = threading.Thread(target=run_agent_thread)
    thread.start()

    async def generate_sse():
        """生成 SSE 流"""
        # 发送开始事件
        yield f"data: {json.dumps({'type': 'start', 'task_id': task_id})}\n\n"

        timeout = parsed_config.get("timeout", 300)
        start_time = asyncio.get_event_loop().time()

        while True:
            # 检查超时
            elapsed = asyncio.get_event_loop().time() - start_time
            if elapsed > timeout:
                yield f"data: {json.dumps({'type': 'error', 'message': f'执行超时（{timeout}秒）'})}\n\n"
                break

            # 检查线程状态和队列
            if not thread.is_alive() and output_queue.empty():
                # 线程结束但没有输出，可能已完成
                break

            try:
                # 从队列获取输出（非阻塞检查）
                event_type, content, llm_calls = output_queue.get(timeout=0.1)
                if event_type == "done":
                    yield f"data: {json.dumps({'type': 'done', 'task_id': task_id, 'result': content, 'llm_calls': llm_calls})}\n\n"
                    break
                elif event_type == "error":
                    yield f"data: {json.dumps({'type': 'error', 'message': content})}\n\n"
                    break
                else:
                    yield f"data: {json.dumps({'type': 'output', 'content': content})}\n\n"
            except queue.Empty:
                # 队列空，继续等待
                await asyncio.sleep(0.05)
                continue

        # 等待线程结束
        thread.join(timeout=1)

    return StreamingResponse(
        generate_sse(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )


@router.get(
    "/agent/list",
    response_model=AgentListResponse,
    tags=["Agent"]
)
async def list_agents(
    api_key: str = Depends(verify_api_key)
):
    """列出所有可用的 Agent"""
    try:
        from simple_agent.builtin_agents import list_available_agents, get_agent_info
        available = list_available_agents()
        agents = []
        for agent_type in available:
            try:
                info = get_agent_info(agent_type)
                agents.append(AgentInfo(
                    name=agent_type,
                    description=info.get("description", ""),
                    version=info.get("version", "1.0.0"),
                    tools=info.get("tools", []),
                    skills=[]  # 可以从配置中读取
                ))
            except Exception as e:
                print(f"[API] 获取 Agent 信息失败 {agent_type}: {e}")

        return AgentListResponse(agents=agents, total=len(agents))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Workflow 相关
# ============================================================================

@router.post(
    "/workflow/execute",
    response_model=WorkflowExecuteResponse,
    tags=["Workflow"]
)
async def execute_workflow(
    request: WorkflowExecuteRequest,
    background_tasks: BackgroundTasks,
    api_key: str = Depends(verify_api_key)
):
    """
    执行 Workflow

    - **workflow_name**: 预定义 Workflow 名称（可选）
    - **steps**: 动态定义 Workflow 步骤（可选）
    - **inputs**: 输入数据
    - **config**: 可选配置
    """
    task_id = str(uuid.uuid4())

    # 创建任务记录
    _tasks[task_id] = {
        "task_id": task_id,
        "type": "workflow",
        "workflow_name": request.workflow_name,
        "steps": request.steps,
        "inputs": request.inputs,
        "config": request.config,
        "status": TaskStatus.PENDING,
        "output": None,
        "files": [],
        "error": None,
        "created_at": datetime.now(),
        "started_at": None,
        "completed_at": None,
    }

    # 启动后台任务
    background_tasks.add_task(_execute_workflow_task, task_id)

    return WorkflowExecuteResponse(
        task_id=task_id,
        status=TaskStatus.RUNNING,
        message="Workflow 任务已提交，正在处理中"
    )


@router.get(
    "/workflow/list",
    response_model=WorkflowListResponse,
    tags=["Workflow"]
)
async def list_workflows(
    api_key: str = Depends(verify_api_key)
):
    """列出所有可用的 Workflow"""
    # TODO: 实现 Workflow 列表
    # 目前返回空列表，后续可以支持预定义 Workflow
    return WorkflowListResponse(workflows=[], total=0)


# ============================================================================
# 任务状态
# ============================================================================

@router.get(
    "/task/{task_id}/status",
    response_model=TaskStatusResponse,
    tags=["Tasks"]
)
async def get_task_status(
    task_id: str,
    task: Dict = Depends(get_task)
):
    """获取任务状态"""
    return TaskStatusResponse(
        task_id=task["task_id"],
        status=task["status"],
        output=task.get("output"),
        files=task.get("files"),
        error=task.get("error"),
        created_at=task.get("created_at"),
        started_at=task.get("started_at"),
        completed_at=task.get("completed_at"),
        duration=(
            (task["completed_at"] - task["started_at"]).total_seconds()
            if task.get("started_at") and task.get("completed_at")
            else None
        ),
        llm_calls=task.get("llm_calls"),
        metadata={
            "type": task.get("type"),
            "agent_name": task.get("agent_name"),
            "workflow_name": task.get("workflow_name"),
        }
    )


@router.delete(
    "/task/{task_id}",
    tags=["Tasks"]
)
async def cancel_task(
    task_id: str,
    task: Dict = Depends(get_task)
):
    """取消任务"""
    if task["status"] in [TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED]:
        return {"message": f"任务已是终态：{task['status']}"}

    task["status"] = TaskStatus.CANCELLED
    task["completed_at"] = datetime.now()

    return {"message": "任务已取消"}


@router.get(
    "/task/{task_id}/files",
    tags=["Tasks"]
)
async def get_task_files(
    task_id: str,
    task: Dict = Depends(get_task)
):
    """获取任务生成的文件列表"""
    files = task.get("files", [])
    return {"task_id": task_id, "files": files, "count": len(files)}


@router.get(
    "/task/{task_id}/file/{file_index}",
    tags=["Tasks"]
)
async def download_task_file(
    task_id: str,
    file_index: int,
    task: Dict = Depends(get_task)
):
    """下载任务生成的文件"""
    files = task.get("files", [])

    if file_index < 0 or file_index >= len(files):
        raise HTTPException(
            status_code=404,
            detail=f"文件索引无效：{file_index}，可用范围 0-{len(files)-1}"
        )

    file_path = files[file_index]

    if not os.path.exists(file_path):
        raise HTTPException(
            status_code=404,
            detail=f"文件不存在：{file_path}"
        )

    # 读取文件内容
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        return {
            "task_id": task_id,
            "file_index": file_index,
            "file_path": file_path,
            "content": content
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"读取文件失败：{str(e)}"
        )


# ============================================================================
# 指标和统计
# ============================================================================

@router.get(
    "/metrics",
    response_model=MetricsResponse,
    tags=["Metrics"]
)
async def get_metrics(
    api_key: str = Depends(verify_api_key)
):
    """获取系统指标"""
    tracker = get_tracker()
    usage = tracker.get_total_usage()

    # 计算活跃 Agent 数量
    active_agents = len([
        t for t in _tasks.values()
        if t["status"] == TaskStatus.RUNNING
    ])

    return MetricsResponse(
        total_tasks=usage["total_tasks"],
        completed_tasks=usage["completed_tasks"],
        failed_tasks=usage["failed_tasks"],
        success_rate=usage["success_rate"],
        avg_duration=usage["avg_duration"],
        total_tokens=usage["total_tokens"],
        active_agents=active_agents,
        uptime=tracker.get_uptime()
    )


@router.get(
    "/usage/daily",
    tags=["Metrics"]
)
async def get_daily_usage(
    days: int = Query(default=7, ge=1, le=30),
    api_key: str = Depends(verify_api_key)
):
    """获取每日用量统计"""
    tracker = get_tracker()
    return {"daily_usage": tracker.get_daily_usage(days)}


# ============================================================================
# 定时任务相关
# ============================================================================

@router.post(
    "/schedule",
    tags=["Scheduled Tasks"],
)
async def create_scheduled_task(
    request: CreateScheduledTaskRequest,
    api_key: str = Depends(verify_api_key)
):
    """
    创建定时任务

    - **schedule_type**: 调度类型 (once/interval/cron)
    - **run_at**: 一次性执行时间 (ISO 格式，如 "2026-03-10T10:00:00")
    - **interval_seconds**: 间隔秒数（如 3600 表示每小时）
    - **cron_expression**: Cron 表达式（如 "*/5 * * * *" 表示每 5 分钟）
    """
    from simple_agent.services.task_scheduler import get_scheduler

    scheduler = get_scheduler()

    # 根据调度类型创建任务
    if request.schedule_type == ScheduleType.ONCE:
        if not request.run_at:
            raise HTTPException(status_code=400, detail="ONCE 类型需要 run_at 参数")
        run_at = datetime.fromisoformat(request.run_at)
        task_id = scheduler.create_once_task(
            name=request.name,
            agent_name=request.agent_name,
            input=request.input,
            run_at=run_at,
            config=request.config,
            description=request.description,
            created_by=api_key,
        )
    elif request.schedule_type == ScheduleType.INTERVAL:
        if not request.interval_seconds:
            raise HTTPException(status_code=400, detail="INTERVAL 类型需要 interval_seconds 参数")
        task_id = scheduler.create_interval_task(
            name=request.name,
            agent_name=request.agent_name,
            input=request.input,
            interval_seconds=request.interval_seconds,
            config=request.config,
            description=request.description,
            created_by=api_key,
        )
    elif request.schedule_type == ScheduleType.CRON:
        if not request.cron_expression:
            raise HTTPException(status_code=400, detail="CRON 类型需要 cron_expression 参数")
        task_id = scheduler.create_cron_task(
            name=request.name,
            agent_name=request.agent_name,
            input=request.input,
            cron_expression=request.cron_expression,
            config=request.config,
            description=request.description,
            created_by=api_key,
        )
    else:
        raise HTTPException(status_code=400, detail=f"未知的调度类型：{request.schedule_type}")

    return {"task_id": task_id, "message": "定时任务已创建"}


@router.get(
    "/schedule",
    response_model=ScheduledTaskListResponse,
    tags=["Scheduled Tasks"],
)
async def list_scheduled_tasks(
    enabled_only: bool = Query(default=False, description="是否只显示启用的任务"),
    api_key: str = Depends(verify_api_key)
):
    """列出所有定时任务"""
    from simple_agent.services.task_scheduler import get_scheduler

    scheduler = get_scheduler()
    tasks = scheduler.list_tasks(enabled_only=enabled_only)

    task_list = [
        ScheduledTaskInfo(
            task_id=task.task_id,
            name=task.name,
            schedule_type=task.schedule_type,
            agent_name=task.agent_name,
            enabled=task.enabled,
            last_run=task.last_run.isoformat() if task.last_run else None,
            next_run=task.next_run.isoformat() if task.next_run else None,
            total_runs=task.total_runs,
            failed_runs=task.failed_runs,
            cron_expression=task.cron_expression,
            interval_seconds=task.interval_seconds,
            created_at=task.created_at.isoformat(),
        )
        for task in tasks
    ]

    return ScheduledTaskListResponse(tasks=task_list, total=len(task_list))


@router.get(
    "/schedule/{task_id}",
    tags=["Scheduled Tasks"],
)
async def get_scheduled_task(
    task_id: str,
    api_key: str = Depends(verify_api_key)
):
    """获取定时任务详情"""
    from simple_agent.services.task_scheduler import get_scheduler

    scheduler = get_scheduler()
    task = scheduler.get_task(task_id)

    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    return {
        "task_id": task.task_id,
        "name": task.name,
        "schedule_type": task.schedule_type.value,
        "agent_name": task.agent_name,
        "input": task.input,
        "enabled": task.enabled,
        "last_run": task.last_run.isoformat() if task.last_run else None,
        "next_run": task.next_run.isoformat() if task.next_run else None,
        "total_runs": task.total_runs,
        "failed_runs": task.failed_runs,
        "cron_expression": task.cron_expression,
        "interval_seconds": task.interval_seconds,
        "created_at": task.created_at.isoformat(),
        "description": task.description,
    }


@router.post(
    "/schedule/{task_id}/enable",
    tags=["Scheduled Tasks"],
)
async def enable_scheduled_task(
    task_id: str,
    api_key: str = Depends(verify_api_key)
):
    """启用定时任务"""
    from simple_agent.services.task_scheduler import get_scheduler

    scheduler = get_scheduler()
    if not scheduler.enable_task(task_id):
        raise HTTPException(status_code=404, detail="任务不存在")
    return {"message": "任务已启用"}


@router.post(
    "/schedule/{task_id}/disable",
    tags=["Scheduled Tasks"],
)
async def disable_scheduled_task(
    task_id: str,
    api_key: str = Depends(verify_api_key)
):
    """禁用定时任务"""
    from simple_agent.services.task_scheduler import get_scheduler

    scheduler = get_scheduler()
    if not scheduler.disable_task(task_id):
        raise HTTPException(status_code=404, detail="任务不存在")
    return {"message": "任务已禁用"}


@router.delete(
    "/schedule/{task_id}",
    tags=["Scheduled Tasks"],
)
async def delete_scheduled_task(
    task_id: str,
    api_key: str = Depends(verify_api_key)
):
    """删除定时任务"""
    from simple_agent.services.task_scheduler import get_scheduler

    scheduler = get_scheduler()
    if not scheduler.delete_task(task_id):
        raise HTTPException(status_code=404, detail="任务不存在")
    return {"message": "任务已删除"}


# ============================================================================
# 定时任务执行回调
# ============================================================================

def _execute_scheduled_task(scheduled_task):
    """执行定时任务（回调函数）"""
    from simple_agent.services.task_scheduler import get_scheduler

    # 创建一个普通任务来执行
    task_id = str(uuid.uuid4())

    _tasks[task_id] = {
        "task_id": task_id,
        "type": "agent",
        "agent_name": scheduled_task.agent_name,
        "input": scheduled_task.input,
        "config": scheduled_task.config,
        "status": TaskStatus.PENDING,
        "output": None,
        "files": [],
        "error": None,
        "created_at": datetime.now(),
        "started_at": None,
        "completed_at": None,
        "scheduled_task_id": scheduled_task.task_id,  # 关联定时任务 ID
    }

    # 执行任务
    _execute_agent_task(task_id)

    print(f"[定时任务] {scheduled_task.name} 执行完成，状态：{_tasks[task_id]['status']}")


# ============================================================================
# 任务执行器
# ============================================================================

def _execute_agent_task(task_id: str):
    """后台执行 Agent 任务（支持 Session 记忆）"""
    task = _tasks.get(task_id)
    if not task:
        return

    try:
        # 更新状态
        task["status"] = TaskStatus.RUNNING
        task["started_at"] = datetime.now()

        # 启动用量追踪
        tracker = get_tracker()
        tracker.start_task(task_id, task["agent_name"])

        # 创建 Agent
        from simple_agent.builtin_agents import create_builtin_agent
        from simple_agent.core.llm import OpenAILLM

        agent = create_builtin_agent(task["agent_name"], OpenAILLM())

        # === Session 记忆恢复 ===
        from simple_agent.services.session_output import get_session_output_manager
        session_manager = get_session_output_manager()
        current_session = session_manager.get_current_session()

        # 恢复记忆到 Agent
        if current_session and current_session.memory:
            if hasattr(agent, "memory") and hasattr(agent.memory, "messages"):
                agent.memory.messages = current_session.memory.copy()
                print(f"[Session] 恢复 {len(current_session.memory)} 条历史消息")

        # 执行任务（同步调用，在后台线程中运行）
        config = task.get("config", {})
        verbose = config.get("verbose", True)
        debug = config.get("debug", False)
        timeout = config.get("timeout", 300)

        # 重置 LLM 调用计数器
        agent.reset_llm_call_count()

        # 在独立线程中执行，支持超时
        result = _run_agent_with_timeout(agent, task["input"], verbose, debug, timeout)

        # 获取 LLM 调用次数
        llm_calls = agent.get_llm_call_count()

        # 更新任务状态
        task["output"] = result
        task["llm_calls"] = llm_calls  # 保存 LLM 调用次数
        task["status"] = TaskStatus.COMPLETED
        task["completed_at"] = datetime.now()

        # === Session 记忆保存 ===
        if current_session:
            # 保存对话记忆
            if hasattr(agent, "memory") and hasattr(agent.memory, "messages"):
                session_manager.save_memory(agent.memory.messages)

            # 保存输出
            session_manager.save_output(
                task_id=task_id,
                input_text=task["input"],
                result=result,
                files=task.get("files", []),
            )
            print(f"[Session] 保存输出到 {current_session.session_id}")

        # 更新用量追踪
        tracker.complete_task(task_id, "completed")

    except TimeoutError as e:
        task["status"] = TaskStatus.FAILED
        task["error"] = f"任务执行超时：{str(e)}"
        task["completed_at"] = datetime.now()
        tracker.complete_task(task_id, "failed")

    except Exception as e:
        task["status"] = TaskStatus.FAILED
        task["error"] = str(e)
        task["completed_at"] = datetime.now()
        tracker.complete_task(task_id, "failed")


def _execute_workflow_task(task_id: str):
    """后台执行 Workflow 任务"""
    task = _tasks.get(task_id)
    if not task:
        return

    try:
        # 更新状态
        task["status"] = TaskStatus.RUNNING
        task["started_at"] = datetime.now()

        # 启动用量追踪
        tracker = get_tracker()
        tracker.start_task(task_id, task.get("workflow_name", "workflow"))

        # 执行 Workflow
        from simple_agent.swarm.scheduler.workflow import Workflow, WorkflowStep
        from simple_agent.builtin_agents import create_builtin_agent
        from simple_agent.core.llm import OpenAILLM

        inputs = task.get("inputs", {})
        steps_config = task.get("steps", [])

        # 动态创建 Workflow
        workflow = Workflow()

        for step_config in steps_config:
            agent_name = step_config.get("agent_name")
            step_name = step_config.get("name", agent_name)
            input_key = step_config.get("input_key")
            output_key = step_config.get("output_key")

            agent = create_builtin_agent(agent_name, OpenAILLM())
            step = WorkflowStep(
                name=step_name,
                agent=agent,
                input_key=input_key,
                output_key=output_key,
            )
            workflow.add_step(step)

        # 执行 Workflow
        config = task.get("config", {})
        verbose = config.get("verbose", True)
        debug = config.get("debug", False)

        result = workflow.run(
            inputs.get("input", ""),
            verbose=verbose,
            debug=debug,
        )

        # 更新任务状态
        task["output"] = result.get("_last_output", "")
        task["status"] = TaskStatus.COMPLETED
        task["completed_at"] = datetime.now()

        # 更新用量追踪
        tracker.complete_task(task_id, "completed")

    except Exception as e:
        task["status"] = TaskStatus.FAILED
        task["error"] = str(e)
        task["completed_at"] = datetime.now()
        tracker = get_tracker()
        tracker.complete_task(task_id, "failed")


def _run_agent_with_timeout(agent, input_text: str, verbose: bool, debug: bool, timeout: int) -> str:
    """带超时的 Agent 执行"""
    result_container = {"result": None, "error": None}

    def target():
        try:
            result_container["result"] = agent.run(input_text, verbose=verbose, debug=debug)
        except Exception as e:
            result_container["error"] = e

    thread = threading.Thread(target=target)
    thread.start()
    thread.join(timeout=timeout)

    if thread.is_alive():
        raise TimeoutError(f"Agent 执行超时（{timeout}秒）")

    if result_container["error"]:
        raise result_container["error"]

    return result_container["result"]


# ============================================================================
# 会话管理
# ============================================================================

@router.post(
    "/session/create",
    tags=["Session"]
)
async def create_session(
    request: CreateSessionRequest,
):
    """
    创建会话

    - **persistent**: 是否持久化（临时会话只在内存中）
    - **name**: 可选会话名称（未提供时自动生成）
    """
    from simple_agent.services.session_output import (
        get_session_output_manager,
        SessionType,
    )

    manager = get_session_output_manager()
    session_type = SessionType.PERSISTENT if request.persistent else SessionType.TEMPORARY

    session = manager.create_session(session_type, name=request.name)

    return {
        "session_id": session.session_id,
        "session_type": session.session_type.value,
        "name": session.name,
        "alias": session.alias,
        "task_count": len(session.tasks),
        "created_at": session.created_at if isinstance(session.created_at, str) else (session.created_at.isoformat() if session.created_at else None),
    }


@router.get(
    "/session/list",
    response_model=SessionListResponse,
    tags=["Session"]
)
async def list_sessions():
    """列出所有会话"""
    from simple_agent.services.session_output import get_session_output_manager

    manager = get_session_output_manager()
    sessions = manager.list_sessions()

    session_list = [
        SessionInfo(
            session_id=s.get("session_id"),
            session_type=s.get("session_type"),
            name=s.get("name"),
            alias=s.get("alias"),
            summary=s.get("summary"),
            task_count=s.get("task_count", 0),
            created_at=s.get("created_at"),
            is_current=s.get("is_current", False),
        )
        for s in sessions
    ]

    return SessionListResponse(sessions=session_list, total=len(session_list))


@router.get(
    "/session/current",
    tags=["Session"]
)
async def get_current_session():
    """获取当前会话"""
    from simple_agent.services.session_output import get_session_output_manager

    manager = get_session_output_manager()
    session = manager.get_current_session()

    if not session:
        return {"message": "当前无活动会话"}

    return {
        "session_id": session.session_id,
        "session_type": session.session_type.value,
        "name": session.name,
        "alias": session.alias,
        "summary": session.summary,
        "task_count": len(session.tasks),
        "created_at": session.created_at if isinstance(session.created_at, str) else (session.created_at.isoformat() if session.created_at else None),
    }


@router.post(
    "/session/switch",
    tags=["Session"]
)
async def switch_session(
    request: SwitchSessionRequest,
):
    """
    切换会话（恢复记忆）

    - **session_id**: 会话 ID 或别名
    """
    from simple_agent.services.session_output import get_session_output_manager

    manager = get_session_output_manager()
    result = manager.switch_session(request.session_id)

    if not result:
        raise HTTPException(status_code=404, detail=f"会话不存在: {request.session_id}")

    session = manager.get_current_session()
    return {
        "session_id": session.session_id,
        "session_type": session.session_type.value,
        "name": session.name,
        "alias": session.alias,
        "task_count": len(session.tasks),
        "message": f"已切换到会话: {session.get_display_name()}",
    }


@router.delete(
    "/session/{session_id}",
    tags=["Session"]
)
async def delete_session(
    session_id: str,
):
    """删除会话"""
    from simple_agent.services.session_output import get_session_output_manager

    manager = get_session_output_manager()
    result = manager.delete_session(session_id)

    if not result:
        raise HTTPException(status_code=404, detail=f"会话不存在: {session_id}")

    return {"message": f"已删除会话: {session_id}"}


@router.post(
    "/session/alias",
    tags=["Session"]
)
async def set_session_alias(
    request: SetAliasRequest,
):
    """设置会话别名"""
    from simple_agent.services.session_output import get_session_output_manager

    manager = get_session_output_manager()
    result = manager.set_alias(request.session_id, request.alias)

    if not result:
        raise HTTPException(status_code=404, detail="会话不存在")

    return {"message": f"已设置别名: {request.session_id} -> {request.alias}"}


@router.post(
    "/session/promote",
    tags=["Session"]
)
async def promote_session(
    request: PromoteSessionRequest = None,
):
    """
    升级会话为持久化

    - **session_id**: 会话 ID（可选，默认当前会话）
    """
    from simple_agent.services.session_output import get_session_output_manager

    manager = get_session_output_manager()
    session_ref = request.session_id if request else None

    result = manager.promote_to_persistent(session_ref)

    if not result:
        raise HTTPException(status_code=400, detail="升级失败")

    session = manager.get_current_session()
    return {
        "session_id": session.session_id,
        "session_type": session.session_type.value,
        "message": f"已升级为持久化会话: {session.session_id}",
    }


@router.get(
    "/session/history",
    response_model=SessionHistoryResponse,
    tags=["Session"]
)
async def get_session_history(
    session_id: Optional[str] = Query(None, description="会话 ID（默认当前）"),
):
    """获取会话任务历史"""
    from simple_agent.services.session_output import get_session_output_manager

    manager = get_session_output_manager()
    outputs = manager.get_outputs(session_id)

    # 获取当前会话 ID
    if not session_id:
        session = manager.get_current_session()
        session_id = session.session_id if session else "unknown"

    tasks = [
        {
            "task_id": o.task_id,
            "input": o.input,
            "result": o.result,
            "files": o.files,
            "created_at": o.created_at.isoformat() if o.created_at else None,
        }
        for o in outputs
    ]

    return SessionHistoryResponse(session_id=session_id, tasks=tasks)
