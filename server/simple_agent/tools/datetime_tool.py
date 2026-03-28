"""
时间日期工具 - 获取当前日期时间
"""

from datetime import datetime
from typing import Optional
from simple_agent.core.tool import BaseTool, ToolResult


class GetCurrentDateTool(BaseTool):
    """获取当前日期和时间"""

    @property
    def name(self) -> str:
        return "GetCurrentDateTool"

    @property
    def description(self) -> str:
        return "获取当前日期、星期和时间。用于需要知道今天日期的场景，如天气查询前获取日期。"

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "format": {
                    "type": "string",
                    "enum": ["simple", "detailed"],
                    "description": "输出格式：simple（简洁）或 detailed（详细）",
                    "default": "simple"
                }
            }
        }

    def execute(
        self,
        format: str = "simple"
    ) -> ToolResult:
        """
        执行日期查询

        Args:
            format: 输出格式
                - simple: "2026年3月28日 星期五"
                - detailed: 包含具体时间
        """
        now = datetime.now()

        week_days = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]
        week_day = week_days[now.weekday()]

        if format == "detailed":
            result = f"""当前时间信息：
日期：{now.year}年{now.month}月{now.day}日
星期：{week_day}
时间：{now.hour:02d}:{now.minute:02d}:{now.second:02d}
时区：本地时区
"""
        else:
            result = f"{now.year}年{now.month}月{now.day}日 {week_day}"

        return ToolResult(success=True, output=result)