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
    # 用户反馈
    '/rate', '/feedback',
    # 输出风格
    '/style',
    # 历史记录
    '/history',
    # 统计分析
    '/stats',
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
            print("  /rate [1-5]    对最近输出评分（收集反馈）")
            print("  /feedback      提交反馈意见")
            print("  /style         显示当前输出风格")
            print("  /style <style> 设置输出风格（concise/detailed/professional）")
            print("  /history [n]   显示最近 n 条历史（默认10）")
            print("  /history search <keyword>  搜索历史记录")
            print("  /stats         显示评分统计和反馈数量")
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

        # 用户反馈命令
        if user_input.startswith("/rate"):
            handle_rate_command(user_input)
            continue

        if user_input.startswith("/feedback"):
            handle_feedback_command(user_input)
            continue

        # 输出风格命令
        if user_input.startswith("/style"):
            handle_style_command(user_input)
            continue

        # 历史记录命令
        if user_input.startswith("/history"):
            handle_history_command(user_input)
            continue

        # 统计分析命令
        if user_input == "/stats":
            handle_stats_command()
            continue

        # 执行任务（流式输出）
        try:
            print(f"\n[流式输出]")
            start_time = time.time()
            llm_calls = 0
            # 传递输出风格配置
            config = {"style": _output_style}
            for chunk in client.stream_agent("cli", user_input, config=config):
                if chunk.startswith("__META__: "):
                    # 提取元数据
                    llm_calls = int(chunk.split(": ", 1)[1])
                else:
                    print(chunk, end="", flush=True)
            print()  # 换行

            # 显示统计信息
            elapsed_time = time.time() - start_time
            print(f"\n[统计] LLM 调用: {llm_calls} 次 | 端到端耗时: {elapsed_time:.2f}s")

            # 记录最近输出时间（用于评分）
            _last_output_time = start_time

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


# ========== 用户反馈相关 ==========

# 全局变量：最近一次输出和时间
_last_output_time = None
_output_style = "detailed"  # 默认详细风格

def handle_rate_command(cmd: str):
    """处理评分命令"""
    import json
    from datetime import datetime
    from pathlib import Path

    parts = cmd.split(maxsplit=1)
    rating = parts[1] if len(parts) > 1 else None

    if rating:
        try:
            score = int(rating)
            if score < 1 or score > 5:
                print("\n[错误] 评分范围 1-5")
                return
        except ValueError:
            print("\n[错误] 请输入数字 1-5")
            return
    else:
        # 交互式评分
        print("\n请对最近一次输出评分（1-5星）：")
        try:
            score_input = input("评分: ").strip()
            score = int(score_input)
            if score < 1 or score > 5:
                print("[错误] 评分范围 1-5")
                return
        except (ValueError, EOFError):
            print("[取消] 未评分")
            return

    # 保存反馈
    feedback_dir = Path.home() / ".claude" / "feedback"
    feedback_dir.mkdir(parents=True, exist_ok=True)
    feedback_file = feedback_dir / "feedback.json"

    feedback_entry = {
        "timestamp": datetime.now().isoformat(),
        "rating": score,
        "style": _output_style,
        "session": "default"
    }

    # 加载现有反馈
    if feedback_file.exists():
        with open(feedback_file, "r") as f:
            feedbacks = json.load(f)
    else:
        feedbacks = []

    feedbacks.append(feedback_entry)

    # 保存
    with open(feedback_file, "w") as f:
        json.dump(feedbacks, f, indent=2)

    stars = "⭐" * score
    print(f"\n已记录评分: {stars} ({score}/5)")
    print(f"反馈数据已保存到: {feedback_file}")


def handle_feedback_command(cmd: str):
    """处理反馈意见命令"""
    import json
    from datetime import datetime
    from pathlib import Path

    parts = cmd.split(maxsplit=1)
    feedback_text = parts[1] if len(parts) > 1 else None

    if not feedback_text:
        print("\n请输入反馈意见：")
        try:
            feedback_text = input("反馈: ").strip()
            if not feedback_text:
                print("[取消] 未输入反馈")
                return
        except EOFError:
            print("[取消] 未输入反馈")
            return

    # 保存反馈
    feedback_dir = Path.home() / ".claude" / "feedback"
    feedback_dir.mkdir(parents=True, exist_ok=True)
    feedback_file = feedback_dir / "feedback.json"

    feedback_entry = {
        "timestamp": datetime.now().isoformat(),
        "feedback": feedback_text,
        "type": "comment",
        "style": _output_style
    }

    if feedback_file.exists():
        with open(feedback_file, "r") as f:
            feedbacks = json.load(f)
    else:
        feedbacks = []

    feedbacks.append(feedback_entry)

    with open(feedback_file, "w") as f:
        json.dump(feedbacks, f, indent=2)

    print(f"\n已记录反馈: {feedback_text[:50]}...")
    print("感谢您的反馈！")


def handle_style_command(cmd: str):
    """处理输出风格命令"""
    global _output_style

    parts = cmd.split(maxsplit=1)
    new_style = parts[1] if len(parts) > 1 else None

    valid_styles = {"concise", "detailed", "professional"}

    if new_style:
        new_style = new_style.lower()
        if new_style not in valid_styles:
            print(f"\n[错误] 无效风格。可选: {', '.join(valid_styles)}")
            return
        _output_style = new_style
        print(f"\n已设置输出风格: {new_style}")
    else:
        print(f"\n当前输出风格: {_output_style}")
        print("可选风格:")
        print("  - concise: 简洁（快速回答）")
        print("  - detailed: 详细（完整分析）")
        print("  - professional: 专业（技术深度）")


def handle_history_command(cmd: str):
    """处理历史记录命令"""
    import json
    from pathlib import Path

    parts = cmd.split(maxsplit=2)
    subcmd = parts[1] if len(parts) > 1 else "10"

    # 搜索模式
    if subcmd == "search" and len(parts) > 2:
        keyword = parts[2]
        search_history(keyword)
        return

    # 显示最近 n 条
    try:
        n = int(subcmd)
    except ValueError:
        n = 10

    # 从 session 文件读取
    session_dir = Path.home() / ".claude" / "sessions"
    if not session_dir.exists():
        print("\n[提示] 无历史记录")
        return

    # 查找最近的 session 文件
    session_files = sorted(session_dir.glob("*.json"), key=lambda f: f.stat().st_mtime, reverse=True)
    if not session_files:
        print("\n[提示] 无历史记录")
        return

    # 读取最近文件
    latest_file = session_files[0]
    with open(latest_file, "r") as f:
        try:
            session_data = json.load(f)
        except json.JSONDecodeError:
            print("\n[错误] 无法读取历史记录")
            return

    messages = session_data.get("messages", [])
    user_messages = [m for m in messages if m.get("role") == "user"]

    print(f"\n历史记录（最近 {min(n, len(user_messages))} 条）：")
    print("-" * 40)

    for i, msg in enumerate(user_messages[-n:], 1):
        content = msg.get("content", "")
        # 截断长内容
        if len(content) > 60:
            content = content[:60] + "..."
        timestamp = msg.get("timestamp", "未知时间")
        print(f"{i}. [{timestamp}] {content}")


def search_history(keyword: str):
    """搜索历史记录"""
    import json
    from pathlib import Path

    session_dir = Path.home() / ".claude" / "sessions"
    if not session_dir.exists():
        print("\n[提示] 无历史记录")
        return

    print(f"\n搜索关键词: {keyword}")
    print("-" * 40)

    count = 0
    for session_file in session_dir.glob("*.json"):
        with open(session_file, "r") as f:
            try:
                data = json.load(f)
                messages = data.get("messages", [])
                for msg in messages:
                    content = msg.get("content", "")
                    if keyword.lower() in content.lower():
                        # 截断显示
                        if len(content) > 100:
                            content = content[:100] + "..."
                        print(f"  - {content}")
                        count += 1
            except json.JSONDecodeError:
                continue

    print(f"\n找到 {count} 条匹配记录")


def handle_stats_command():
    """处理统计分析命令"""
    import json
    from pathlib import Path
    from datetime import datetime

    feedback_file = Path.home() / ".claude" / "feedback" / "feedback.json"

    if not feedback_file.exists():
        print("\n[提示] 无统计数据")
        print("使用 /rate 命令对输出评分，建立反馈闭环")
        return

    with open(feedback_file, "r") as f:
        feedbacks = json.load(f)

    if not feedbacks:
        print("\n[提示] 无统计数据")
        return

    # 统计评分
    ratings = [fb for fb in feedbacks if "rating" in fb]
    comments = [fb for fb in feedbacks if fb.get("type") == "comment"]

    print("\n" + "="*50)
    print("📊 用户反馈统计")
    print("="*50)

    if ratings:
        avg_rating = sum(r["rating"] for r in ratings) / len(ratings)
        rating_dist = {}
        for r in ratings:
            score = r["rating"]
            rating_dist[score] = rating_dist.get(score, 0) + 1

        print(f"\n评分统计 ({len(ratings)} 条):")
        print(f"  平均分: {avg_rating:.2f}/5")
        stars_avg = "⭐" * int(avg_rating)
        print(f"  星级: {stars_avg}")

        print("\n评分分布:")
        for score in range(5, 0, -1):
            count = rating_dist.get(score, 0)
            stars = "⭐" * score
            bar = "█" * count
            print(f"  {stars}: {bar} ({count})")

    if comments:
        print(f"\n反馈意见 ({len(comments)} 条):")
        for fb in comments[-5:]:  # 显示最近5条
            feedback = fb.get("feedback", "")
            if len(feedback) > 50:
                feedback = feedback[:50] + "..."
            timestamp = fb.get("timestamp", "")
            print(f"  - [{timestamp}] {feedback}")

    # 风格统计
    style_counts = {}
    for fb in feedbacks:
        style = fb.get("style", "unknown")
        style_counts[style] = style_counts.get(style, 0) + 1

    if style_counts:
        print(f"\n输出风格使用:")
        for style, count in sorted(style_counts.items(), key=lambda x: -x[1]):
            print(f"  - {style}: {count} 次")

    print("\n" + "="*50)


if __name__ == "__main__":
    main()