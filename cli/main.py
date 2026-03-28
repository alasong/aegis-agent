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

from cli.api_client import ApiClient, ServerNotAvailableError
import argparse
import time


# CLI 命令列表（用于 Tab 补全）
CLI_COMMANDS = [
    # 会话管理
    '/sessions', '/session', '/clear',
    # Agent 管理
    '/new', '/update', '/switch', '/list', '/info', '/save', '/load',
    # 工作流
    '/workflow',
    # 调试
    '/debug',
    # 后台任务
    '/bg', '/tasks', '/result', '/cancel', '/task_stats',
    # 守护进程
    '/start', '/stop', '/restart', '/status', '/logs', '/install-service',
    # 其他
    '/help', '/exit',
]


def setup_readline_completer():
    """设置 readline 自动补全"""
    try:
        import gnureadline as readline
    except ImportError:
        try:
            import readline
        except ImportError:
            return False

    def completer(text, state):
        """补全函数"""
        try:
            options = [cmd for cmd in CLI_COMMANDS if cmd.startswith(text)]
            if state < len(options):
                return options[state]
            return None
        except Exception:
            return None

    readline.set_completer(completer)
    readline.set_completer_delims(' \t\n')
    readline.parse_and_bind("tab: complete")
    return True


def main():
    parser = argparse.ArgumentParser(description="Simple Agent CLI")
    parser.add_argument("input", nargs="?", help="任务描述")
    parser.add_argument("--server", type=str, default="http://localhost:8000",
                       help="Server 地址（默认 http://localhost:8000）")
    parser.add_argument("--agent", type=str, default="cli",
                       help="Agent 类型（默认 cli）")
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
            print(f"\n[流式输出]")
            start_time = time.time()
            llm_calls = 0
            for chunk in client.stream_agent(args.agent, args.input):
                if chunk.startswith("__META__: "):
                    # 提取元数据
                    llm_calls = int(chunk.split(": ", 1)[1])
                else:
                    print(chunk, end="", flush=True)
            print()  # 换行

            # 显示统计信息
            elapsed_time = time.time() - start_time
            print(f"\n[统计] LLM 调用: {llm_calls} 次 | 端到端耗时: {elapsed_time:.2f}s")

        except ServerNotAvailableError as e:
            print(f"\n[错误] Server 不可用: {e}")
        except Exception as e:
            print(f"\n[错误] {e}")

        return

    # 交互模式
    interactive_mode(client)


def interactive_mode(client: ApiClient):
    """交互模式"""
    # 启用 Tab 补全
    setup_readline_completer()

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
            print("  /info          显示当前信息（日期、位置）")
            print("  /sessions      列出所有会话")
            print("  /session       显示当前会话")
            print("  /session new   创建新会话")
            print("  /session <ID>  切换会话（自动恢复历史）")
            print("  /exit          退出")
            continue

        if user_input == "/info":
            from datetime import datetime
            now = datetime.now()
            print(f"\n📅 **日期时间**：{now.strftime('%Y年%m月%d日 %A %H:%M')}")
            print(f"📍 **位置**：Singapore, Singapore")
            print(f"🖥️ **Server**：{client.base_url}")
            continue

        if user_input.startswith("/session"):
            handle_session_command(client, user_input)
            continue

        if user_input == "/sessions":
            handle_session_command(client, "/session list")
            continue

        # 执行任务（流式输出）
        try:
            print(f"\n[流式输出]")
            start_time = time.time()
            llm_calls = 0
            for chunk in client.stream_agent("cli", user_input):
                if chunk.startswith("__META__: "):
                    # 提取元数据
                    llm_calls = int(chunk.split(": ", 1)[1])
                else:
                    print(chunk, end="", flush=True)
            print()  # 换行

            # 显示统计信息
            elapsed_time = time.time() - start_time
            print(f"\n[统计] LLM 调用: {llm_calls} 次 | 端到端耗时: {elapsed_time:.2f}s")

        except Exception as e:
            print(f"\n[错误] {e}")


def handle_session_command(client: ApiClient, cmd: str):
    """处理会话命令（支持历史恢复）"""
    parts = cmd.split(maxsplit=1)
    subcmd = parts[1] if len(parts) > 1 else ""

    try:
        if subcmd == "new":
            result = client.create_session()
            print(f"\n已创建会话: {result.get('session_id')}")
        elif subcmd == "list":
            sessions = client.list_sessions()
            print(f"\n会话列表 ({len(sessions)} 个):")
            for s in sessions:
                current = " [当前]" if s.get("is_current") else ""
                name = s.get("alias") or s.get("name") or s.get("session_id")
                print(f"  - {name}{current} ({s.get('task_count', 0)} 任务)")
        elif subcmd:
            # 切换会话
            result = client.switch_session(subcmd)
            print(f"\n已切换: {result.get('message', subcmd)}")

            # 获取历史记录
            history = client.get_session_history()
            if history:
                print(f"\n历史记录 ({len(history)} 条):")
                for i, task in enumerate(history[-5:], 1):  # 显示最近 5 条
                    input_preview = task.get("input", "")[:30]
                    print(f"  {i}. {input_preview}...")
        else:
            current = client.get_current_session()
            if current:
                name = current.get("alias") or current.get("name") or current.get("session_id")
                print(f"\n当前会话: {name}")
                print(f"  任务数: {current.get('task_count', 0)}")
            else:
                print("\n当前无会话")
    except Exception as e:
        print(f"\n[错误] {e}")


if __name__ == "__main__":
    main()