"""
会话管理命令

简化设计:
- /sessions              列出所有会话
- /session               显示当前会话
- /session <ID/别名>     切换会话（自动恢复记忆）
- /session new [-p]      创建新会话（自动命名，-p 持久化）
- /session del <ID>      删除会话
- /session alias <ID> <别名>  设置别名
- /session promote [ID]  临时会话升级为持久化
- /session history [ID]  查看任务历史
- /clear                 清空当前会话记忆
"""

from typing import List, Dict, Any, Optional
from simple_agent.cli_commands import CommandHandler, CommandResult


class SessionsCommand(CommandHandler):
    """列出所有会话"""

    @property
    def name(self) -> str:
        return "sessions"

    @property
    def description(self) -> str:
        return "列出所有会话"

    def execute(self, args: List[str], context: Dict[str, Any]) -> CommandResult:
        try:
            from simple_agent.core.session_output import get_session_output_manager, SessionType

            manager = get_session_output_manager()
            sessions = manager.list_sessions()

            if not sessions:
                return CommandResult.ok(
                    "暂无会话\n\n"
                    "提示：执行任务会自动创建临时会话\n"
                    "      /session new -p 创建持久化会话"
                )

            lines = [f"\n{'─'*50}"]
            lines.append(f"会话列表 ({len(sessions)} 个)")
            lines.append(f"{'─'*50}")

            for s in sessions:
                current = " ✓" if s.get("is_current") else ""
                type_tag = "[临时]" if s.get("session_type") == "temporary" else "[持久]"

                display = s.get("alias") or s.get("name") or s.get("session_id")
                lines.append(f"  {type_tag} {display}{current}")

                # 摘要：优先 summary，否则显示创建时间
                if s.get("summary"):
                    lines.append(f"         摘要: {s['summary']}")
                elif s.get("created_at"):
                    created = s["created_at"][:16].replace("T", " ")
                    lines.append(f"         创建: {created}")

                lines.append(f"         ID: {s['session_id']} | 任务: {s['task_count']}")

            lines.append(f"\n{'─'*50}")
            lines.append("/session <ID> 切换会话（自动恢复记忆）")

            return CommandResult.ok("\n".join(lines))

        except Exception as e:
            return CommandResult.error("获取会话列表失败", str(e))


class SessionCommand(CommandHandler):
    """会话管理主命令"""

    @property
    def name(self) -> str:
        return "session"

    @property
    def description(self) -> str:
        return "会话管理"

    @property
    def usage(self) -> str:
        return "/session [new|del|alias|promote|history] [参数]"

    def execute(self, args: List[str], context: Dict[str, Any]) -> CommandResult:
        try:
            from simple_agent.core.session_output import (
                get_session_output_manager,
                SessionType,
            )

            manager = get_session_output_manager()
            cli_agent = context.get('cli_agent')

            # 无参数：显示当前会话
            if not args:
                current = manager.get_current_session()
                if current:
                    type_str = "临时" if current.is_temporary() else "持久化"
                    lines = [
                        f"当前会话: {current.get_display_name()}",
                        f"  类型: {type_str}",
                        f"  ID: {current.session_id}",
                        f"  任务数: {len(current.tasks)}",
                    ]
                    if current.summary:
                        lines.append(f"  摘要: {current.summary}")
                    return CommandResult.ok("\n".join(lines))
                else:
                    return CommandResult.ok("当前无活动会话")

            subcmd = args[0]

            # /session new [-p] [--name 名称]
            if subcmd == "new":
                persistent = "-p" in args or "--persistent" in args

                # 提取名称（如果有）
                name = None
                if "--name" in args:
                    idx = args.index("--name")
                    if idx + 1 < len(args):
                        name = args[idx + 1]

                session_type = SessionType.PERSISTENT if persistent else SessionType.TEMPORARY
                session = manager.create_session(session_type, name=name)

                type_str = "持久化" if persistent else "临时"
                return CommandResult.ok(
                    f"已创建{type_str}会话: {session.get_display_name()}\n"
                    f"ID: {session.session_id}"
                )

            # /session del <ID>
            if subcmd == "del" and len(args) >= 2:
                if manager.delete_session(args[1]):
                    return CommandResult.ok(f"已删除会话: {args[1]}")
                return CommandResult.error(f"会话不存在: {args[1]}")

            # /session alias <ID> <别名>
            if subcmd == "alias" and len(args) >= 3:
                if manager.set_alias(args[1], args[2]):
                    return CommandResult.ok(f"已设置别名: {args[1]} -> {args[2]}")
                return CommandResult.error("设置别名失败，会话不存在")

            # /session promote [ID]
            if subcmd == "promote":
                session_ref = args[1] if len(args) >= 2 else None
                if manager.promote_to_persistent(session_ref):
                    current = manager.get_current_session()
                    return CommandResult.ok(f"已升级为持久化会话: {current.session_id}")
                return CommandResult.error("升级失败")

            # /session history [ID]
            if subcmd == "history":
                session_ref = args[1] if len(args) >= 2 else None
                outputs = manager.get_outputs(session_ref)

                if not outputs:
                    return CommandResult.ok("会话暂无任务历史")

                lines = [f"\n任务历史 ({len(outputs)} 个):"]
                for i, task in enumerate(outputs[-10:], 1):
                    lines.append(f"  {i}. {task.input[:60]}")
                    if len(task.input) > 60:
                        lines[-1] += "..."

                return CommandResult.ok("\n".join(lines))

            # /session <ID/别名> - 切换会话
            if len(args) == 1 and subcmd not in ("new", "del", "alias", "promote", "history"):
                agent = cli_agent.agent if cli_agent else None
                if manager.switch_session(subcmd, agent):
                    session = manager.get_current_session()
                    return CommandResult.ok(
                        f"已切换到会话: {session.get_display_name()}\n"
                        f"任务数: {len(session.tasks)}"
                    )
                return CommandResult.error(f"会话不存在: {subcmd}")

            return CommandResult.error(
                "用法错误",
                "用法:\n"
                "  /session              显示当前会话\n"
                "  /session <ID/别名>    切换会话（自动恢复记忆）\n"
                "  /session new [-p]     创建新会话（-p 持久化）\n"
                "  /session del <ID>     删除会话\n"
                "  /session alias <ID> <别名>  设置别名\n"
                "  /session promote [ID] 临时→持久化\n"
                "  /session history [ID] 查看任务历史"
            )

        except Exception as e:
            return CommandResult.error("会话管理失败", str(e))


class ClearCommand(CommandHandler):
    """清空当前会话记忆"""

    @property
    def name(self) -> str:
        return "clear"

    @property
    def description(self) -> str:
        return "清空当前会话记忆"

    def execute(self, args: List[str], context: Dict[str, Any]) -> CommandResult:
        try:
            agent = context.get('current_agent')
            cli_agent = context.get('cli_agent')

            if agent and hasattr(agent, 'memory') and hasattr(agent.memory, 'clear'):
                agent.memory.clear()
                return CommandResult.ok("记忆已清空")
            elif cli_agent and hasattr(cli_agent, 'clear_memory'):
                cli_agent.clear_memory()
                return CommandResult.ok("记忆已清空")
            else:
                return CommandResult.error("暂无可清空的记忆")

        except Exception as e:
            return CommandResult.error("清空记忆失败", str(e))


def get_session_commands() -> List[CommandHandler]:
    """获取会话相关命令"""
    return [
        SessionsCommand(),
        SessionCommand(),
        ClearCommand(),
    ]