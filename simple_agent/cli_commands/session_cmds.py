"""
会话管理命令

命令列表:
- /sessions - 列出所有会话
- /session - 显示当前会话
- /session <名称> - 切换会话
- /session new <名称> [--persistent] - 创建新会话
- /session del <名称> - 删除会话
- /session continue <会话ID> <消息> - 继续会话交互
- /session promote [会话ID] - 升级临时会话为持久化
- /session history [会话ID] - 查看会话任务历史
- /session end [会话ID] - 结束会话
- /clear - 清空当前会话记忆
"""

from typing import List, Dict, Any, Optional
from simple_agent.cli_commands import CommandHandler, CommandResult


class SessionListCommand(CommandHandler):
    """列出所有会话"""

    @property
    def name(self) -> str:
        return "sessions"

    @property
    def description(self) -> str:
        return "列出所有会话（临时和持久化）"

    def execute(self, args: List[str], context: Dict[str, Any]) -> CommandResult:
        try:
            from simple_agent.core.session_output import get_session_output_manager, SessionType

            manager = get_session_output_manager()

            # 列出所有会话
            all_sessions = manager.list_sessions()

            if not all_sessions:
                return CommandResult.ok("暂无会话\n\n提示：执行任务会自动创建临时会话")

            lines = [f"\n{'='*60}"]
            lines.append(f"会话列表 ({len(all_sessions)} 个):")
            lines.append(f"{'='*60}")

            # 分类显示
            temp_sessions = [s for s in all_sessions if s.get("session_type") == "temporary"]
            persistent_sessions = [s for s in all_sessions if s.get("session_type") == "persistent"]

            if temp_sessions:
                lines.append("\n临时会话（内存中，重启丢失）:")
                for s in temp_sessions:
                    current = " [当前]" if s.get("is_current") else ""
                    lines.append(f"  - {s['session_id']}{current} (任务: {s['task_count']})")

            if persistent_sessions:
                lines.append("\n持久化会话:")
                for s in persistent_sessions:
                    current = " [当前]" if s.get("is_current") else ""
                    lines.append(f"  - {s['session_id']}{current}")
                    lines.append(f"      任务: {s['task_count']}, 更新: {s['updated_at'][:16]}")

            lines.append(f"\n{'='*60}")
            lines.append("提示: /session continue <会话ID> <消息> 继续交互")

            return CommandResult.ok("\n".join(lines))

        except Exception as e:
            return CommandResult.error("获取会话列表失败", str(e))


class SessionCommand(CommandHandler):
    """会话管理命令（主命令）"""

    @property
    def name(self) -> str:
        return "session"

    @property
    def description(self) -> str:
        return "会话管理（显示/切换/创建/删除/继续）"

    @property
    def usage(self) -> str:
        return "/session [new|del|continue|promote|history|end] [参数]"

    def execute(self, args: List[str], context: Dict[str, Any]) -> CommandResult:
        try:
            from simple_agent.core.session_output import (
                get_session_output_manager,
                SessionType,
            )

            manager = get_session_output_manager()
            cli_agent = context.get('cli_agent')

            if len(args) == 0:
                # 显示当前会话
                current = manager.get_current_session()
                if current:
                    return CommandResult.ok(
                        f"当前会话：{current.session_id}\n"
                        f"类型：{current.session_type.value}\n"
                        f"任务数：{len(current.tasks)}"
                    )
                else:
                    return CommandResult.ok("当前无活动会话")

            # 解析子命令
            subcmd = args[0]

            if subcmd == "new" and len(args) >= 2:
                # /session new <name> [--persistent]
                session_name = args[1]
                persistent = "--persistent" in args or "-p" in args

                session_type = SessionType.PERSISTENT if persistent else SessionType.TEMPORARY
                session = manager.create_session(session_type, session_name)

                if session:
                    type_str = "持久化" if persistent else "临时"
                    return CommandResult.ok(f"已创建{type_str}会话：{session_name}")
                else:
                    return CommandResult.error(f"创建会话失败：{session_name}")

            elif subcmd == "continue" and len(args) >= 3:
                # /session continue <session_id> <message>
                session_id = args[1]
                message = " ".join(args[2:])

                if not cli_agent:
                    return CommandResult.error("CLI Agent 未初始化")

                try:
                    result = manager.continue_session(session_id, message, cli_agent.agent)
                    return CommandResult.ok(f"继续会话 {session_id}:\n{result}")
                except ValueError as e:
                    return CommandResult.error(str(e))
                except Exception as e:
                    return CommandResult.error(f"继续会话失败", str(e))

            elif subcmd == "promote":
                # /session promote [session_id]
                session_id = args[1] if len(args) >= 2 else None

                if manager.promote_to_persistent(session_id):
                    current = manager.get_current_session()
                    return CommandResult.ok(f"已升级为持久化会话：{current.session_id}")
                else:
                    return CommandResult.error("升级失败，会话不存在或已是持久化")

            elif subcmd == "del" and len(args) >= 2:
                # /session del <name>
                if manager.delete_session(args[1]):
                    return CommandResult.ok(f"已删除会话：{args[1]}")
                else:
                    return CommandResult.error(f"会话不存在：{args[1]}")

            elif subcmd == "history":
                # /session history [session_id]
                session_id = args[1] if len(args) >= 2 else None
                outputs = manager.get_outputs(session_id)

                if not outputs:
                    return CommandResult.ok("会话暂无任务历史")

                lines = [f"\n任务历史 ({len(outputs)} 个):"]
                for task in outputs[-10:]:  # 最近10个
                    lines.append(f"  - {task.task_id}")
                    lines.append(f"      输入: {task.input[:50]}...")
                    lines.append(f"      时间: {task.created_at[:16]}")

                return CommandResult.ok("\n".join(lines))

            elif subcmd == "end":
                # /session end [session_id]
                session_id = args[1] if len(args) >= 2 else None

                if manager.close_session(session_id):
                    return CommandResult.ok("会话已结束")
                else:
                    return CommandResult.error("结束会话失败")

            elif len(args) == 1:
                # /session <name> - 切换会话
                if manager.switch_session(args[0]):
                    return CommandResult.ok(f"已切换到会话：{args[0]}")
                else:
                    return CommandResult.error(f"会话不存在：{args[0]}")

            else:
                return CommandResult.error(
                    "用法错误",
                    "用法:\n"
                    "  /session                        显示当前会话\n"
                    "  /session <名称>                  切换会话\n"
                    "  /session new <名称> [--persistent]  创建新会话\n"
                    "  /session del <名称>              删除会话\n"
                    "  /session continue <会话ID> <消息>   继续会话交互\n"
                    "  /session promote [会话ID]        升级为持久化\n"
                    "  /session history [会话ID]        查看任务历史\n"
                    "  /session end [会话ID]            结束会话"
                )

        except Exception as e:
            return CommandResult.error("会话管理失败", str(e))


class SessionNewCommand(CommandHandler):
    """创建新会话（快捷命令）"""

    @property
    def name(self) -> str:
        return "session new"

    @property
    def description(self) -> str:
        return "创建新会话（--persistent 创建持久化会话）"

    def execute(self, args: List[str], context: Dict[str, Any]) -> CommandResult:
        if not args:
            return CommandResult.error("请提供会话名称", "用法：/session new <名称> [--persistent]")

        try:
            from simple_agent.core.session_output import get_session_output_manager, SessionType

            manager = get_session_output_manager()

            session_name = args[0]
            persistent = "--persistent" in args or "-p" in args

            session_type = SessionType.PERSISTENT if persistent else SessionType.TEMPORARY
            session = manager.create_session(session_type, session_name)

            if session:
                type_str = "持久化" if persistent else "临时"
                return CommandResult.ok(f"已创建{type_str}会话：{session_name}")
            else:
                return CommandResult.error(f"创建会话失败：{session_name}")

        except Exception as e:
            return CommandResult.error("创建会话失败", str(e))


class SessionDelCommand(CommandHandler):
    """删除会话（快捷命令）"""

    @property
    def name(self) -> str:
        return "session del"

    @property
    def description(self) -> str:
        return "删除会话"

    def execute(self, args: List[str], context: Dict[str, Any]) -> CommandResult:
        if not args:
            return CommandResult.error("请提供会话名称", "用法：/session del <名称>")

        try:
            from simple_agent.core.session_output import get_session_output_manager

            manager = get_session_output_manager()

            if manager.delete_session(args[0]):
                return CommandResult.ok(f"已删除会话：{args[0]}")
            else:
                return CommandResult.error(f"会话不存在：{args[0]}")

        except Exception as e:
            return CommandResult.error("删除会话失败", str(e))


class SessionContinueCommand(CommandHandler):
    """继续会话交互"""

    @property
    def name(self) -> str:
        return "session continue"

    @property
    def description(self) -> str:
        return "在指定会话中继续交互"

    @property
    def usage(self) -> str:
        return "/session continue <会话ID> <消息>"

    def execute(self, args: List[str], context: Dict[str, Any]) -> CommandResult:
        if len(args) < 2:
            return CommandResult.error(
                "参数不足",
                "用法：/session continue <会话ID> <消息>"
            )

        try:
            from simple_agent.core.session_output import get_session_output_manager

            manager = get_session_output_manager()
            cli_agent = context.get('cli_agent')

            if not cli_agent:
                return CommandResult.error("CLI Agent 未初始化")

            session_id = args[0]
            message = " ".join(args[1:])

            result = manager.continue_session(session_id, message, cli_agent.agent)
            return CommandResult.ok(str(result))

        except ValueError as e:
            return CommandResult.error(str(e))
        except Exception as e:
            return CommandResult.error("继续会话失败", str(e))


class SessionPromoteCommand(CommandHandler):
    """升级临时会话为持久化"""

    @property
    def name(self) -> str:
        return "session promote"

    @property
    def description(self) -> str:
        return "将临时会话升级为持久化会话"

    def execute(self, args: List[str], context: Dict[str, Any]) -> CommandResult:
        try:
            from simple_agent.core.session_output import get_session_output_manager

            manager = get_session_output_manager()
            session_id = args[0] if args else None

            if manager.promote_to_persistent(session_id):
                current = manager.get_current_session()
                return CommandResult.ok(f"已升级为持久化会话：{current.session_id}")
            else:
                return CommandResult.error("升级失败，会话不存在或已是持久化")

        except Exception as e:
            return CommandResult.error("升级失败", str(e))


class SessionHistoryCommand(CommandHandler):
    """查看会话任务历史"""

    @property
    def name(self) -> str:
        return "session history"

    @property
    def description(self) -> str:
        return "查看会话的任务历史"

    def execute(self, args: List[str], context: Dict[str, Any]) -> CommandResult:
        try:
            from simple_agent.core.session_output import get_session_output_manager

            manager = get_session_output_manager()
            session_id = args[0] if args else None
            outputs = manager.get_outputs(session_id)

            if not outputs:
                return CommandResult.ok("会话暂无任务历史")

            lines = [f"\n任务历史 ({len(outputs)} 个):"]
            for task in outputs:
                lines.append(f"\n  任务: {task.task_id}")
                lines.append(f"    输入: {task.input[:80]}...")
                lines.append(f"    时间: {task.created_at}")
                if task.files:
                    lines.append(f"    文件: {len(task.files)} 个")

            return CommandResult.ok("\n".join(lines))

        except Exception as e:
            return CommandResult.error("获取历史失败", str(e))


class SessionEndCommand(CommandHandler):
    """结束会话"""

    @property
    def name(self) -> str:
        return "session end"

    @property
    def description(self) -> str:
        return "结束当前或指定会话"

    def execute(self, args: List[str], context: Dict[str, Any]) -> CommandResult:
        try:
            from simple_agent.core.session_output import get_session_output_manager

            manager = get_session_output_manager()
            session_id = args[0] if args else None

            if manager.close_session(session_id):
                return CommandResult.ok("会话已结束")
            else:
                return CommandResult.error("结束会话失败")

        except Exception as e:
            return CommandResult.error("结束会话失败", str(e))


class ClearCommand(CommandHandler):
    """清空当前会话记忆"""

    @property
    def name(self) -> str:
        return "clear"

    @property
    def description(self) -> str:
        return "清空当前会话的记忆"

    def execute(self, args: List[str], context: Dict[str, Any]) -> CommandResult:
        try:
            agent = context.get('current_agent')
            cli_agent = context.get('cli_agent')

            if agent:
                agent.memory.clear()
                return CommandResult.ok(f"{agent.name} 记忆已清空")
            elif cli_agent:
                cli_agent.clear_memory()
                return CommandResult.ok("CLI Agent 记忆已清空")
            else:
                return CommandResult.error("暂无 Agent")

        except Exception as e:
            return CommandResult.error("清空记忆失败", str(e))


def get_session_commands() -> List[CommandHandler]:
    """获取所有会话相关命令"""
    return [
        SessionListCommand(),
        SessionCommand(),
        SessionNewCommand(),
        SessionDelCommand(),
        SessionContinueCommand(),
        SessionPromoteCommand(),
        SessionHistoryCommand(),
        SessionEndCommand(),
        ClearCommand(),
    ]