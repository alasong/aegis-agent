"""
Simple Agent CLI - 命令行客户端

连接远程 Server 执行任务。

使用:
    python -m cli                        # 交互模式
    python -m cli "帮我写个函数"          # 单次任务
    python -m cli --server URL           # 指定 Server 地址
"""

import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from simple_agent.client import ApiClient, ServerNotAvailableError
import argparse
import time


def main():
    parser = argparse.ArgumentParser(description="Simple Agent CLI")
    parser.add_argument("input", nargs="?", help="任务描述")
    parser.add_argument("--server", type=str, default="http://localhost:8000",
                       help="Server 地址（默认 http://localhost:8000）")
    parser.add_argument("--agent", type=str, default="developer",
                       help="Agent 类型（默认 developer）")
    args = parser.parse_args()

    # 创建客户端
    client = ApiClient(args.server)

    # 检查 Server 状态
    status = client.check_status()
    if not status.available:
        print(f"\n[错误] 无法连接 Server: {args.server}")
        print(f"  {status.error}")
        print(f"\n请确保 Server 已启动:")
        print(f"  cd server && python main.py")
        return

    # 单次任务模式
    if args.input:
        print(f"\n[CLI] 发送任务到 {args.server}")
        print(f"  Agent: {args.agent}")
        print(f"  任务: {args.input[:50]}{'...' if len(args.input) > 50 else ''}")

        try:
            task_id = client.run_agent(args.agent, args.input)
            print(f"\n[任务提交] {task_id}")

            # 等待结果
            while True:
                task_status = client.get_task_status(task_id)
                if task_status["status"] == "completed":
                    result = task_status.get("output", "")
                    print(f"\n[结果]\n{result[:1000]}{'...' if len(result) > 1000 else ''}")
                    break
                elif task_status["status"] == "failed":
                    print(f"\n[失败] {task_status.get('error', '未知错误')}")
                    break
                time.sleep(0.5)

        except ServerNotAvailableError as e:
            print(f"\n[错误] Server 不可用: {e}")
        except Exception as e:
            print(f"\n[错误] {e}")

        return

    # 交互模式
    interactive_mode(client)


def interactive_mode(client: ApiClient):
    """交互模式"""
    print(f"\n{'='*50}")
    print("Simple Agent CLI - 交互模式")
    print(f"{'='*50}")
    print(f"Server: {client.base_url}")
    print("命令: /help | /sessions | /session | /exit")
    print(f"{'='*50}")

    session_name = "default"

    while True:
        prompt = f"\n[CLI | {session_name}] 你："

        try:
            user_input = input(prompt).strip()
        except (EOFError, KeyboardInterrupt):
            print("\n再见!")
            break

        if not user_input:
            continue

        if user_input == "/exit":
            print("再见!")
            break

        if user_input == "/help":
            print("\n命令:")
            print("  /sessions    列出会话")
            print("  /session     当前会话")
            print("  /session <ID> 切换会话")
            print("  /exit        退出")
            continue

        if user_input.startswith("/session"):
            handle_session_command(client, user_input)
            continue

        # 执行任务
        try:
            task_id = client.run_agent("developer", user_input)
            print(f"\n[提交] {task_id}")

            while True:
                task_status = client.get_task_status(task_id)
                if task_status["status"] == "completed":
                    result = task_status.get("output", "")
                    print(f"\n{result[:500]}{'...' if len(result) > 500 else ''}")
                    break
                elif task_status["status"] == "failed":
                    print(f"\n[失败] {task_status.get('error')}")
                    break
                time.sleep(0.5)

        except Exception as e:
            print(f"\n[错误] {e}")


def handle_session_command(client: ApiClient, cmd: str):
    """处理会话命令"""
    parts = cmd.split(maxsplit=1)
    subcmd = parts[1] if len(parts) > 1 else ""

    try:
        if subcmd == "new":
            result = client.create_session()
            print(f"\n已创建会话: {result.get('session_id')}")
        elif subcmd:
            result = client.switch_session(subcmd)
            print(f"\n已切换: {result.get('message', subcmd)}")
        else:
            current = client.get_current_session()
            if current:
                print(f"\n当前会话: {current.get('name', current.get('session_id'))}")
            else:
                print("\n当前无会话")
    except Exception as e:
        print(f"\n[错误] {e}")


if __name__ == "__main__":
    main()