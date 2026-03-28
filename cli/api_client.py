"""
API Client - Server API 客户端

CLI 通过此客户端与 Server 通信，支持:
- HTTP REST: 任务提交、状态查询、会话管理
- SSE: 流式输出（Agent 执行过程实时推送）

使用示例:
    client = ApiClient("http://localhost:8000")

    # 检查 Server 是否可用
    if client.is_available():
        # 运行 Agent
        task_id = client.run_agent("developer", "帮我写个函数")

        # 流式获取输出
        for chunk in client.stream_agent("developer", "帮我写个函数"):
            print(chunk)

        # 获取结果
        result = client.get_task_result(task_id)

        # 会话管理
        session = client.create_session(persistent=True)
        client.switch_session(session["session_id"])
"""

import json
import time
import requests
from typing import Dict, Any, Optional, Iterator, List
from dataclasses import dataclass


class ApiClientError(Exception):
    """API 客户端错误"""

    def __init__(self, message: str, status_code: Optional[int] = None, detail: Optional[str] = None):
        super().__init__(message)
        self.status_code = status_code
        self.detail = detail


class ServerNotAvailableError(ApiClientError):
    """Server 不可用"""
    pass


class RetryConfig:
    """重试配置"""

    def __init__(
        self,
        max_retries: int = 3,
        retry_delay: float = 1.0,
        retry_on: List[int] = [502, 503, 504],  # 重试的 HTTP 状态码
    ):
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.retry_on = retry_on


@dataclass
class ServerStatus:
    """Server 状态"""
    available: bool
    version: str = ""
    uptime: float = 0.0
    error: str = ""


class ApiClient:
    """Server API 客户端"""

    def __init__(
        self,
        base_url: str = "http://localhost:8000",
        timeout: Optional[float] = None,  # None = 无超时，适合长时间任务
        retry_config: Optional[RetryConfig] = None,
    ):
        """
        初始化客户端

        Args:
            base_url: Server 地址
            timeout: 请求超时时间（秒），None 表示不限制（适合 coding/研究等长任务）
            retry_config: 重试配置（可选）
        """
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.retry_config = retry_config or RetryConfig()
        self._session: Optional[requests.Session] = None

    def _get_session(self) -> requests.Session:
        """获取 HTTP Session"""
        if self._session is None:
            self._session = requests.Session()
            # 禁用代理（直接连接 localhost）
            self._session.trust_env = False
        return self._session

    def _request(
        self,
        method: str,
        path: str,
        retry: bool = True,
        **kwargs
    ) -> Dict[str, Any]:
        """
        发送 HTTP 请求（支持重试）

        Args:
            method: HTTP 方法
            path: API 路径
            retry: 是否启用重试
            **kwargs: requests 参数

        Returns:
            响应数据

        Raises:
            ServerNotAvailableError: Server 不可用
            ApiClientError: API 错误（包含详细信息）
        """
        url = f"{self.base_url}{path}"
        session = self._get_session()
        kwargs.setdefault("timeout", self.timeout)

        last_error = None
        retries = 0
        max_retries = self.retry_config.max_retries if retry else 0

        while retries <= max_retries:
            try:
                response = session.request(method, url, **kwargs)

                # 成功响应
                if response.status_code < 400:
                    return response.json()

                # 5xx 错误 - 可重试
                if response.status_code >= 500:
                    detail = ""
                    try:
                        detail = response.json().get("detail", "")
                    except:
                        detail = response.text[:200]

                    if response.status_code in self.retry_config.retry_on and retries < max_retries:
                        retries += 1
                        last_error = ServerNotAvailableError(
                            f"Server 错误 {response.status_code}，正在重试 ({retries}/{max_retries})",
                            status_code=response.status_code,
                            detail=detail,
                        )
                        time.sleep(self.retry_config.retry_delay * retries)
                        continue

                    raise ServerNotAvailableError(
                        f"Server 错误: {response.status_code}",
                        status_code=response.status_code,
                        detail=detail,
                    )

                # 4xx 错误 - 不重试
                if response.status_code >= 400:
                    detail = ""
                    try:
                        resp_json = response.json()
                        detail = resp_json.get("detail", str(resp_json))
                    except:
                        detail = response.text[:200]

                    raise ApiClientError(
                        f"API 错误 [{response.status_code}]: {detail}",
                        status_code=response.status_code,
                        detail=detail,
                    )

            except requests.exceptions.ConnectionError as e:
                if retries < max_retries:
                    retries += 1
                    last_error = ServerNotAvailableError(
                        f"无法连接 Server，正在重试 ({retries}/{max_retries})",
                        status_code=None,
                        detail=str(e),
                    )
                    time.sleep(self.retry_config.retry_delay * retries)
                    continue
                raise ServerNotAvailableError(
                    f"无法连接 Server: {self.base_url}",
                    status_code=None,
                    detail=str(e),
                )

            except requests.exceptions.Timeout as e:
                if retries < max_retries:
                    retries += 1
                    last_error = ServerNotAvailableError(
                        f"请求超时，正在重试 ({retries}/{max_retries})",
                        status_code=None,
                        detail=f"timeout={self.timeout}s",
                    )
                    time.sleep(self.retry_config.retry_delay * retries)
                    continue
                raise ServerNotAvailableError(
                    f"Server 超时: {self.base_url}",
                    status_code=None,
                    detail=f"timeout={self.timeout}s",
                )

            except json.JSONDecodeError as e:
                raise ApiClientError(
                    f"响应解析失败: {e}",
                    status_code=None,
                    detail=str(e),
                )

        # 所有重试失败
        if last_error:
            raise last_error
        raise ServerNotAvailableError("未知错误", status_code=None, detail="")

    # ========================================================================
    # Server 状态
    # ========================================================================

    def check_status(self) -> ServerStatus:
        """
        检查 Server 状态

        Returns:
            ServerStatus: 状态信息
        """
        try:
            data = self._request("GET", "/api/v1/health")
            return ServerStatus(
                available=True,
                version=data.get("version", ""),
                uptime=data.get("uptime", 0.0),
            )
        except ServerNotAvailableError as e:
            return ServerStatus(available=False, error=str(e))
        except ApiClientError as e:
            return ServerStatus(available=False, error=str(e))

    def is_available(self) -> bool:
        """检查 Server 是否可用"""
        return self.check_status().available

    # ========================================================================
    # Agent 操作
    # ========================================================================

    def execute_session_task(
        self,
        session_id: str,
        agent_name: str,
        input_text: str,
        config: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        在指定 Session 中执行任务（推荐入口）

        自动绑定 Session 上下文，恢复/保存记忆。

        Args:
            session_id: 会话 ID
            agent_name: Agent 名称
            input_text: 输入内容
            config: 可选配置

        Returns:
            任务结果
        """
        params = {
            "agent_name": agent_name,
            "input": input_text,
        }
        if config:
            params["config"] = json.dumps(config)

        return self._request("POST", f"/api/v1/session/{session_id}/task", params=params)

    def run_agent(
        self,
        agent_name: str,
        input_text: str,
        config: Optional[Dict[str, Any]] = None,
        instance_id: Optional[str] = None,
    ) -> str:
        """
        运行 Agent（提交任务）

        Args:
            agent_name: Agent 名称
            input_text: 输入内容
            config: 可选配置
            instance_id: 可选实例 ID

        Returns:
            task_id: 任务 ID
        """
        data = self._request("POST", "/api/v1/agent/run", json={
            "agent_name": agent_name,
            "input": input_text,
            "config": config or {},
            "instance_id": instance_id,
        })

        return data["task_id"]

    def get_task_status(self, task_id: str) -> Dict[str, Any]:
        """
        获取任务状态

        Args:
            task_id: 任务 ID

        Returns:
            任务状态信息
        """
        return self._request("GET", f"/api/v1/task/{task_id}/status")

    def get_task_result(self, task_id: str) -> Optional[str]:
        """
        获取任务结果

        Args:
            task_id: 任务 ID

        Returns:
            任务输出结果（如果已完成）
        """
        status = self.get_task_status(task_id)
        if status.get("status") == "completed":
            return status.get("output")
        return None

    def cancel_task(self, task_id: str) -> bool:
        """
        取消任务

        Args:
            task_id: 任务 ID

        Returns:
            是否成功
        """
        try:
            self._request("DELETE", f"/api/v1/task/{task_id}")
            return True
        except ApiClientError:
            return False

    def stream_agent(
        self,
        agent_name: str,
        input_text: str,
        config: Optional[Dict[str, Any]] = None,
    ) -> Iterator[str]:
        """
        流式运行 Agent（SSE）

        Args:
            agent_name: Agent 名称
            input_text: 输入内容
            config: 可选配置

        Returns:
            Iterator[str]: 输出流

        Note:
            最后一个 yield 会是包含元数据的字符串，格式: "__META__: {llm_calls}"
        """
        url = f"{self.base_url}/api/v1/agent/stream"
        session = self._get_session()

        params = {
            "agent_name": agent_name,
            "input": input_text,
        }
        if config:
            params["config"] = json.dumps(config)

        try:
            with session.get(url, params=params, stream=True, timeout=self.timeout) as response:
                if response.status_code >= 400:
                    raise ApiClientError(f"流式请求失败: {response.status_code}")

                for line in response.iter_lines(decode_unicode=True):
                    if line:
                        # SSE 格式: "data: {...}"
                        if line.startswith("data: "):
                            data_str = line[6:]
                            try:
                                data = json.loads(data_str)
                                if data.get("type") == "output":
                                    yield data.get("content", "")
                                elif data.get("type") == "done":
                                    # 返回最终结果
                                    result = data.get("result", "")
                                    llm_calls = data.get("llm_calls", 0)
                                    if result:
                                        yield result
                                    # 返回元数据标记
                                    yield f"__META__: {llm_calls}"
                                    break
                                elif data.get("type") == "error":
                                    raise ApiClientError(data.get("message", "未知错误"))
                            except json.JSONDecodeError:
                                yield data_str  # 非 JSON 格式，直接输出

        except requests.exceptions.ConnectionError:
            raise ServerNotAvailableError(f"无法连接 Server: {self.base_url}")
        except requests.exceptions.Timeout:
            raise ServerNotAvailableError(f"流式请求超时")

    def list_agents(self) -> List[Dict[str, Any]]:
        """列出可用 Agent"""
        data = self._request("GET", "/api/v1/agent/list")
        return data.get("agents", [])

    # ========================================================================
    # 会话管理
    # ========================================================================

    def create_session(
        self,
        persistent: bool = False,
        name: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        创建会话

        Args:
            persistent: 是否持久化
            name: 可选名称

        Returns:
            会话信息
        """
        data = self._request("POST", "/api/v1/session/create", json={
            "persistent": persistent,
            "name": name,
        })
        return data

    def list_sessions(self) -> List[Dict[str, Any]]:
        """列出所有会话"""
        data = self._request("GET", "/api/v1/session/list")
        return data.get("sessions", [])

    def get_current_session(self) -> Optional[Dict[str, Any]]:
        """获取当前会话"""
        try:
            return self._request("GET", "/api/v1/session/current")
        except ApiClientError:
            return None

    def switch_session(self, session_id: str) -> Dict[str, Any]:
        """
        切换会话（恢复记忆）

        Args:
            session_id: 会话 ID 或别名

        Returns:
            会话信息
        """
        return self._request("POST", "/api/v1/session/switch", json={
            "session_id": session_id,
        })

    def delete_session(self, session_id: str) -> bool:
        """删除会话"""
        try:
            self._request("DELETE", f"/api/v1/session/{session_id}")
            return True
        except ApiClientError:
            return False

    def set_alias(self, session_id: str, alias: str) -> bool:
        """设置会话别名"""
        try:
            self._request("POST", "/api/v1/session/alias", json={
                "session_id": session_id,
                "alias": alias,
            })
            return True
        except ApiClientError:
            return False

    def promote_session(self, session_id: Optional[str] = None) -> Dict[str, Any]:
        """
        升级会话为持久化

        Args:
            session_id: 会话 ID（默认当前）

        Returns:
            会话信息
        """
        return self._request("POST", "/api/v1/session/promote", json={
            "session_id": session_id,
        })

    def get_session_history(self, session_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """获取会话历史"""
        params = {}
        if session_id:
            params["session_id"] = session_id

        data = self._request("GET", "/api/v1/session/history", params=params)
        return data.get("tasks", [])

    # ========================================================================
    # 工作流
    # ========================================================================

    def execute_workflow(
        self,
        workflow_name: Optional[str] = None,
        steps: Optional[List[Dict[str, Any]]] = None,
        inputs: Optional[Dict[str, Any]] = None,
        config: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        执行工作流

        Args:
            workflow_name: 预定义工作流名称
            steps: 动态步骤
            inputs: 输入数据
            config: 配置

        Returns:
            task_id: 任务 ID
        """
        data = self._request("POST", "/api/v1/workflow/execute", json={
            "workflow_name": workflow_name,
            "steps": steps,
            "inputs": inputs or {},
            "config": config or {},
        })
        return data["task_id"]

    # ========================================================================
    # 指标
    # ========================================================================

    def get_metrics(self) -> Dict[str, Any]:
        """获取系统指标"""
        return self._request("GET", "/api/v1/metrics")

    # ========================================================================
    # 文件下载
    # ========================================================================

    def get_task_files(self, task_id: str) -> Dict[str, Any]:
        """
        获取任务生成的文件列表

        Args:
            task_id: 任务 ID

        Returns:
            {"task_id": "...", "files": [...], "count": N}
        """
        return self._request("GET", f"/api/v1/task/{task_id}/files")

    def download_task_file(
        self,
        task_id: str,
        file_index: int,
        save_to: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        下载任务生成的文件

        Args:
            task_id: 任务 ID
            file_index: 文件索引（0-based）
            save_to: 本地保存路径（可选，默认不保存）

        Returns:
            {"task_id": "...", "file_index": N, "file_path": "...", "content": "..."}
        """
        result = self._request("GET", f"/api/v1/task/{task_id}/file/{file_index}")

        if save_to and result.get("content"):
            with open(save_to, 'w', encoding='utf-8') as f:
                f.write(result["content"])
            result["saved_to"] = save_to

        return result

    def download_all_files(
        self,
        task_id: str,
        output_dir: str
    ) -> List[Dict[str, Any]]:
        """
        下载任务的所有文件到指定目录

        Args:
            task_id: 任务 ID
            output_dir: 输出目录

        Returns:
            下载结果列表
        """
        import os

        files_info = self.get_task_files(task_id)
        files = files_info.get("files", [])

        if not files:
            return []

        os.makedirs(output_dir, exist_ok=True)
        results = []

        for i, file_path in enumerate(files):
            # 从原路径提取文件名
            filename = os.path.basename(file_path)
            save_path = os.path.join(output_dir, filename)

            result = self.download_task_file(task_id, i, save_to=save_path)
            results.append(result)

        return results

    # ========================================================================
    # 清理
    # ========================================================================

    def close(self):
        """关闭客户端"""
        if self._session:
            self._session.close()
            self._session = None