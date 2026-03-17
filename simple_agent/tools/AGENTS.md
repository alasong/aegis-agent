# AGENTS.md - 工具层（Tools Domain）

> **优先级**：Domain（覆盖 Root）
> **适用范围**：`simple_agent/tools/` 目录下所有代码

---

## 1. 工具开发规范（Tool Development）

**OVERRIDES**: 无（补充 Root#1）

### 1.1 工具接口

```python
from simple_agent.core.tool import BaseTool, ToolResult

class MyTool(BaseTool):
    """工具描述（必须）"""

    @property
    def name(self) -> str:
        return "MyTool"

    @property
    def description(self) -> str:
        return "工具功能说明"

    def execute(self, **kwargs) -> ToolResult:
        """
        执行逻辑

        Returns:
            ToolResult(success=True/False, output="...", error="...")
        """
        try:
            # 执行逻辑
            result = self._do_work(**kwargs)
            return ToolResult(success=True, output=result)
        except Exception as e:
            return ToolResult(success=False, error=str(e))
```

### 1.2 必须实现

| 方法/属性 | 要求 |
|-----------|------|
| `name` | 唯一标识，大驼峰命名 |
| `description` | 功能说明，用于 LLM 理解 |
| `execute(**kwargs)` | 主执行逻辑 |
| `get_openai_tool_schema()` | OpenAI 工具定义 |

### 1.3 禁止行为

```python
# ❌ 直接抛出异常
raise Exception("工具失败")

# ✅ 返回 ToolResult
return ToolResult(success=False, error="工具失败")
```

---

## 2. 工具分类（Tool Categories）

### 2.1 核心工具（默认加载）

| 工具 | 文件 | 用途 |
|------|------|------|
| `BashTool` | `bash_tool.py` | Shell 命令执行 |
| `ReadFileTool` | `file.py` | 读取文件 |
| `WriteFileTool` | `file.py` | 写入文件 |

### 2.2 Agent 协作工具

| 工具 | 文件 | 用途 |
|------|------|------|
| `InvokeAgentTool` | `agent_tools.py` | 调用单个 Agent |
| `CreateWorkflowTool` | `agent_tools.py` | 创建工作流 |
| `ListAgentsTool` | `agent_tools.py` | 列出可用 Agent |

### 2.3 网络工具

| 工具 | 文件 | 用途 |
|------|------|------|
| `WebSearchTool` | `web_search_tool.py` | 网络搜索 |
| `HttpTool` | `http_tool.py` | HTTP 请求 |

### 2.4 推理工具

| 工具 | 文件 | 用途 |
|------|------|------|
| `TreeOfThoughtTool` | `reasoning_tools.py` | 思维树探索 |
| `IterativeOptimizerTool` | `reasoning_tools.py` | 迭代优化 |
| `SwarmVotingTool` | `reasoning_tools.py` | 群体投票 |

---

## 3. BashTool 安全规范

**OVERRIDES**: Root#3.1（细化）

### 3.1 危险命令检测

```python
DANGEROUS_PATTERNS = [
    r"rm\s+-rf\s+/",
    r"sudo\s+",
    r"chmod\s+777",
    r">\s*/dev/",
    r"mkfs",
    r"dd\s+if=",
    r"curl.*\|\s*bash",
    r"wget.*\|\s*bash",
]
```

### 3.2 执行流程

```
BashTool.execute(cmd)
    ↓
检查危险命令 → 需要确认 → 等待用户确认
    ↓ 安全/已确认
设置沙箱目录
    ↓
执行命令（subprocess）
    ↓
返回 ToolResult
```

### 3.3 超时控制

```python
DEFAULT_TIMEOUT = 300  # 5 分钟
MAX_TIMEOUT = 600      # 10 分钟
```

---

## 4. 文件工具规范

### 4.1 路径限制

```python
# 允许的路径
✓ sandbox/{task_id}/output/file.txt
✓ {output_dir}/result.json

# 禁止的路径
✗ /etc/passwd
✗ ~/.ssh/id_rsa
✗ .env
```

### 4.2 写入保护

```python
# 敏感文件保护
PROTECTED_FILES = [
    ".env",
    "credentials.json",
    "*.key",
    "*.pem",
]

# 检查逻辑
if any(match(file, p) for p in PROTECTED_FILES):
    return ToolResult(success=False, error="受保护文件，禁止写入")
```

---

## 5. 网络工具规范

### 5.1 请求限制

```python
# 超时
REQUEST_TIMEOUT = 30  # 秒

# 重试
MAX_RETRIES = 3
RETRY_DELAY = 1  # 秒

# 并发
MAX_CONCURRENT_REQUESTS = 5
```

### 5.2 响应处理

```python
# 大响应截断
MAX_RESPONSE_SIZE = 100_000  # 字符

# 内容清洗
def sanitize_response(content: str) -> str:
    # 移除敏感信息
    # 截断过长内容
    pass
```

---

## 6. Agent 协作工具规范

### 6.1 InvokeAgentTool

```python
InvokeAgentTool.execute(
    agent_type="developer",    # 必须是有效 Agent 类型
    task="任务描述",           # 必须有明确任务
    output_dir="/path/to/out"  # 可选，输出目录
)
```

### 6.2 CreateWorkflowTool

```python
CreateWorkflowTool.execute(
    workflow=[
        {"agent": "architect", "task": "设计架构"},
        {"agent": "developer", "task": "实现功能"},
        {"agent": "tester", "task": "编写测试"},
    ],
    parallel=True,             # 是否并行执行独立步骤
    output_dir="/path/to/out"
)
```

---

## 7. 工具注册（Tool Registration）

### 7.1 注册到 Registry

```python
from simple_agent.core.resource import repo

# 注册工具类
repo.register_tool(MyTool)

# 获取工具实例
tool = repo.get_tool_instance("MyTool")
```

### 7.2 按需加载

```python
# 工具延迟加载，首次使用时初始化
tool = repo.get_tool_instance("WebSearchTool")  # 此时才加载
```

---

## 8. 错误处理规范

### 8.1 错误类型

| 类型 | 处理方式 |
|------|---------|
| 参数错误 | 返回 `ToolResult(success=False, error="参数说明")` |
| 执行错误 | 返回 `ToolResult(success=False, error="执行错误详情")` |
| 权限错误 | 返回 `ToolResult(success=False, error="权限不足")` |
| 超时错误 | 返回 `ToolResult(success=False, error="操作超时")` |

### 8.2 错误信息规范

```python
# ✅ 好的错误信息
return ToolResult(
    success=False,
    error="文件不存在: /path/to/file.txt"
)

# ❌ 不好的错误信息
return ToolResult(
    success=False,
    error="错误"
)
```

---

## 9. 验证门禁（Gates）

```bash
# 必须通过
./venv/bin/python -m pytest tests/test_tool_execution.py -v
./venv/bin/python -m pytest tests/test_bash_tool.py -v
./venv/bin/python -m pytest tests/test_file_tool_output_protection.py -v
```

---

## 10. 回归测试集

修改 `tools/` 目录必须跑：

```bash
./venv/bin/python -m pytest \
    tests/test_tool_execution.py \
    tests/test_tool_parser.py \
    tests/test_reasoning_tools.py \
    tests/test_web_search_enhanced.py \
    -v
```

---

## 11. Non-goals

本层不负责：
- Agent 调度逻辑 → 见 `swarm/AGENTS.md`
- 工具调用解析 → 见 `core/AGENTS.md`
- API 暴露 → 见 `services/api/AGENTS.md`