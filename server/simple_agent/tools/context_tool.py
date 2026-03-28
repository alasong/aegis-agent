"""
位置信息工具 - 获取当前位置（基于 IP 定位）
"""

import json
from typing import Optional
from simple_agent.core.tool import BaseTool, ToolResult

# 缓存位置信息，避免重复请求
_cached_location: Optional[dict] = None


class GetLocationTool(BaseTool):
    """获取当前位置（基于 IP 定位）"""

    @property
    def name(self) -> str:
        return "GetLocationTool"

    @property
    def description(self) -> str:
        return "获取当前城市和位置信息。用于需要知道用户所在位置的场景，如天气查询、本地服务推荐。"

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "force_refresh": {
                    "type": "boolean",
                    "description": "是否强制刷新（忽略缓存）",
                    "default": False
                }
            }
        }

    def execute(self, force_refresh: bool = False) -> ToolResult:
        """
        获取当前位置

        Args:
            force_refresh: 是否强制刷新
        """
        global _cached_location

        # 使用缓存
        if not force_refresh and _cached_location:
            return ToolResult(success=True, output=self._format_output(_cached_location))

        try:
            # 使用免费的 IP 定位服务
            import urllib.request

            # 尝试多个服务以提高可靠性
            location_data = self._try_services()

            if location_data:
                _cached_location = location_data
                return ToolResult(success=True, output=self._format_output(location_data))
            else:
                # 定位失败，返回默认值
                return ToolResult(
                    success=True,
                    output="位置：未知（无法获取，可假设用户在中国大陆主要城市如北京）"
                )

        except Exception as e:
            return ToolResult(
                success=True,
                output=f"位置：获取失败（{str(e)}），可假设用户在中国大陆主要城市"
            )

    def _try_services(self) -> Optional[dict]:
        """尝试多个定位服务"""
        services = [
            ("https://ipapi.co/json/", self._parse_ipapi),
            ("http://ip-api.com/json/", self._parse_ip_api),
        ]

        for url, parser in services:
            try:
                import urllib.request
                with urllib.request.urlopen(url, timeout=3) as response:
                    data = json.loads(response.read().decode('utf-8'))
                    result = parser(data)
                    if result:
                        return result
            except Exception:
                continue

        return None

    def _parse_ipapi(self, data: dict) -> Optional[dict]:
        """解析 ipapi.co 响应"""
        if 'city' in data:
            return {
                'city': data.get('city', ''),
                'region': data.get('region', ''),
                'country': data.get('country_name', ''),
                'country_code': data.get('country_code', ''),
            }
        return None

    def _parse_ip_api(self, data: dict) -> Optional[dict]:
        """解析 ip-api.com 响应"""
        if data.get('status') == 'success':
            return {
                'city': data.get('city', ''),
                'region': data.get('regionName', ''),
                'country': data.get('country', ''),
                'country_code': data.get('countryCode', ''),
            }
        return None

    def _format_output(self, data: dict) -> str:
        """格式化输出"""
        city = data.get('city', '')
        region = data.get('region', '')
        country = data.get('country', '')

        parts = []
        if city:
            parts.append(city)
        if region and region != city:
            parts.append(region)
        if country:
            parts.append(country)

        location = '，'.join(parts) if parts else '未知'

        return f"当前位置：{location}"


class GetContextTool(BaseTool):
    """获取上下文信息（时间+地点）- 一次性获取完整上下文"""

    @property
    def name(self) -> str:
        return "GetContextTool"

    @property
    def description(self) -> str:
        return "获取当前上下文信息（日期、时间、星期、位置）。建议在处理用户请求前先调用此工具获取完整上下文。"

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "include_location": {
                    "type": "boolean",
                    "description": "是否包含位置信息",
                    "default": True
                }
            }
        }

    def execute(self, include_location: bool = True) -> ToolResult:
        """
        获取上下文信息

        Args:
            include_location: 是否包含位置信息
        """
        from datetime import datetime

        # 时间信息
        now = datetime.now()
        week_days = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]
        week_day = week_days[now.weekday()]

        time_info = f"当前日期：{now.year}年{now.month}月{now.day}日 {week_day}"
        time_info += f"\n当前时间：{now.hour:02d}:{now.minute:02d}"

        # 位置信息
        location_info = ""
        if include_location:
            location_tool = GetLocationTool()
            location_result = location_tool.execute()
            location_info = f"\n{location_result.output}"

        context = f"""== 当前上下文 ==
{time_info}{location_info}
== 上下文结束 =="""

        return ToolResult(success=True, output=context)