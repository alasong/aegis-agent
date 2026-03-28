"""
Simple Agent Server - 服务端入口

启动 API 服务，提供 REST API 和 WebSocket 接口。

使用:
    cd server && python main.py              # 直接运行
    cd server && python main.py --port 9000  # 指定端口
"""

import sys
import os

# 添加当前目录到路径（simple_agent 在此目录下）
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from simple_agent.services.api.server import create_app
import uvicorn
import argparse


def main():
    parser = argparse.ArgumentParser(description="Simple Agent Server")
    parser.add_argument("--port", type=int, default=8000, help="服务端口")
    parser.add_argument("--host", type=str, default="0.0.0.0", help="绑定地址")
    parser.add_argument("--reload", action="store_true", help="开发模式（自动重载）")
    args = parser.parse_args()

    print(f"\n{'='*50}")
    print("Simple Agent Server")
    print(f"{'='*50}")
    print(f"  地址: http://{args.host}:{args.port}")
    print(f"  文档: http://{args.host}:{args.port}/docs")
    print(f"  模式: {'开发' if args.reload else '生产'}")
    print(f"{'='*50}\n")

    uvicorn.run(
        "simple_agent.services.api.server:create_app",
        host=args.host,
        port=args.port,
        reload=args.reload,
        factory=True,
    )


if __name__ == "__main__":
    main()