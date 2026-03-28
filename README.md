# Simple Agent

多 Agent 协作系统 - CLI + Server 分离架构，支持远程部署。

## 架构

```
┌─────────────────┐         ┌─────────────────┐
│   CLI (本地)     │  HTTP   │  Server (远端)  │
│                 │ ──────► │                 │
│  python -m cli  │         │  python main.py │
└─────────────────┘         └─────────────────┘
```

- **CLI** - 轻量客户端，最小依赖
- **Server** - Agent 服务端，核心逻辑

## 快速开始

### 1. 启动 Server

```bash
cd server
pip install -r requirements.txt
python main.py --port 8000
```

Server 启动后访问：
- API 文档: http://localhost:8000/docs
- 健康检查: http://localhost:8000/api/v1/health

### 2. 使用 CLI

```bash
cd cli
pip install -r requirements.txt

# 单次任务
python -m cli "帮我写个排序函数"

# 指定 Server
python -m cli "分析这个项目" --server http://your-server:8000

# 指定 Agent
python -m cli "写单元测试" --agent tester

# 交互模式
python -m cli
```

## 项目结构

```
simple-agent/
├── cli/                    # CLI 客户端
│   ├── main.py             # 入口
│   ├── api_client.py       # Server API 客户端
│   ├── requirements.txt    # 最小依赖
│   └── tests/
│
├── server/                 # Server 服务端
│   ├── main.py             # 入口
│   ├── simple_agent/       # 核心库
│   │   ├── core/           # Agent 核心
│   │   ├── swarm/          # 群体智能
│   │   ├── tools/          # 工具集
│   │   ├── services/       # API 服务
│   │   └── builtin_agents/ # 内置 Agent
│   ├── configs/            # 配置
│   ├── requirements.txt    # 完整依赖
│   └── tests/
│
└── docs/                   # 文档
```

## 核心功能

- **多 Agent 协作** - 25+ 专业 Agent（Developer, Reviewer, Tester 等）
- **群体智能** - 自动分解任务，智能调度
- **并行工作流** - 支持并发执行
- **会话管理** - 支持持久化和恢复
- **REST API** - FastAPI 服务，Swagger 文档

## API 端点

| 端点 | 说明 |
|------|------|
| `POST /api/v1/agent/run` | 提交任务 |
| `GET /api/v1/task/{id}/status` | 查询状态 |
| `GET /api/v1/session/list` | 列出会话 |
| `POST /api/v1/session/create` | 创建会话 |
| `GET /api/v1/agent/list` | 可用 Agent |

## 内置 Agent

| 类别 | Agent |
|------|-------|
| 开发 | developer, architect, reviewer, tester, deployer |
| 产品 | product_manager, documenter, planner |
| AI/ML | ai_researcher, ml_engineer, nlp_engineer |
| 数据 | data_analyst, data_engineer, quant_analyst |
| 金融 | financial_analyst, trading_strategist, risk_manager |

## 运行测试

```bash
# Server 测试
cd server && pytest tests/

# CLI 测试
cd cli && pytest tests/
```

## 远程部署

Server 可部署到任意服务器：

```bash
# 服务端 (remote-server)
cd server
python main.py --host 0.0.0.0 --port 8000

# 客户端 (local)
python -m cli "任务" --server http://remote-server:8000
```

## 依赖

**CLI** (最小):
- requests

**Server**:
- fastapi, uvicorn
- openai, tiktoken
- pydantic, pyyaml
- rich

## License

Apache 2.0