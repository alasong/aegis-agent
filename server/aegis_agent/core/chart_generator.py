"""
ChartGenerator - ASCII 图表生成器

趋势图、对比图、分布图、时间线
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum


class ChartType(Enum):
    """图表类型"""
    TREND = "trend"          # 趋势图
    COMPARISON = "comparison" # 对比图
    DISTRIBUTION = "distribution"  # 分布图
    TIMELINE = "timeline"     # 时间线
    BAR = "bar"              # 柱状图
    PIE = "pie"              # 饼图（文本版）


@dataclass
class ChartData:
    """图表数据"""
    labels: List[str]
    values: List[float]
    title: str = ""
    unit: str = ""


class ChartGenerator:
    """ASCII 图表生成器"""

    def __init__(self, width: int = 40, height: int = 10):
        self.width = width
        self.height = height

    def generate(self, data: ChartData, chart_type: ChartType = None) -> str:
        """
        生成图表

        Args:
            data: 图表数据
            chart_type: 图表类型（可选，自动检测）

        Returns:
            str: ASCII 图表
        """
        if chart_type is None:
            chart_type = self._detect_best_type(data)

        generators = {
            ChartType.TREND: self._render_trend,
            ChartType.COMPARISON: self._render_comparison,
            ChartType.DISTRIBUTION: self._render_distribution,
            ChartType.TIMELINE: self._render_timeline,
            ChartType.BAR: self._render_bar,
            ChartType.PIE: self._render_pie
        }

        generator = generators.get(chart_type, self._render_bar)
        return generator(data)

    def _detect_best_type(self, data: ChartData) -> ChartType:
        """检测最适合的图表类型"""
        # 时间标签 → 趋势图
        time_patterns = ["月", "周", "日", "年", "Q", "month", "week", "day", "year"]
        if any(p in str(data.labels) for p in time_patterns):
            return ChartType.TREND

        # 2-5个值 → 对比图
        if 2 <= len(data.values) <= 5:
            return ChartType.COMPARISON

        # 多个值 → 分布图
        if len(data.values) > 5:
            return ChartType.DISTRIBUTION

        return ChartType.BAR

    def _render_trend(self, data: ChartData) -> str:
        """趋势图"""
        lines = [f"📈 {data.title}", ""]

        if not data.values:
            return "暂无数据"

        max_val = max(data.values)
        min_val = min(data.values)
        range_val = max_val - min_val if max_val != min_val else 1

        # 绘制区域
        chart_height = min(self.height, len(data.values))

        for i, (label, val) in enumerate(zip(data.labels, data.values)):
            # 归一化到高度
            normalized = (val - min_val) / range_val
            bar_len = int(normalized * (self.width - 10))

            # 选择字符
            if val == max_val:
                bar_char = "█"
                marker = " 🔺最高"
            elif val == min_val:
                bar_char = "░"
                marker = " 🔻最低"
            else:
                bar_char = "▓"
                marker = ""

            bar = bar_char * bar_len

            lines.append(f"{label:6s} |{bar} {val:.1f}{data.unit}{marker}")

        # 添加趋势指示
        if len(data.values) >= 2:
            trend = "上升趋势 📈" if data.values[-1] > data.values[0] else "下降趋势 📉"
            lines.append("")
            lines.append(f"趋势判断: {trend}")

        return "\n".join(lines)

    def _render_comparison(self, data: ChartData) -> str:
        """对比图"""
        lines = [f"📊 {data.title}", ""]

        max_val = max(data.values)

        for label, val in zip(data.labels, data.values):
            bar_len = int(val / max_val * (self.width - 15))

            # 根据比例选择颜色标记
            ratio = val / max_val
            if ratio > 0.8:
                marker = "🟢"
            elif ratio > 0.5:
                marker = "🟡"
            else:
                marker = "🔴"

            bar = "█" * bar_len
            lines.append(f"{marker} {label:8s} │{bar} {val:.1f}{data.unit}")

        # 添加对比分析
        lines.append("")
        lines.append("对比分析:")
        sorted_idx = sorted(range(len(data.values)), key=lambda i: data.values[i], reverse=True)
        lines.append(f"  最高: {data.labels[sorted_idx[0]]} ({data.values[sorted_idx[0]]:.1f})")
        lines.append(f"  最低: {data.labels[sorted_idx[-1]]} ({data.values[sorted_idx[-1]]:.1f})")

        return "\n".join(lines)

    def _render_distribution(self, data: ChartData) -> str:
        """分布图"""
        lines = [f"📉 {data.title} - 分布图", ""]

        # 分桶
        bucket_count = min(10, len(data.values))
        min_val = min(data.values)
        max_val = max(data.values)
        bucket_size = (max_val - min_val) / bucket_count if max_val != min_val else 1

        buckets = [0] * bucket_count
        for val in data.values:
            idx = min(int((val - min_val) / bucket_size), bucket_count - 1)
            buckets[idx] += 1

        max_count = max(buckets)

        for i, count in enumerate(buckets):
            start = min_val + i * bucket_size
            end = start + bucket_size

            bar_len = int(count / max_count * (self.width - 15)) if max_count > 0 else 0
            bar = "▓" * bar_len

            lines.append(f"{start:5.1f}-{end:5.1f} │{bar} {count}")

        # 统计信息
        lines.append("")
        avg = sum(data.values) / len(data.values)
        lines.append(f"平均值: {avg:.2f}")
        lines.append(f"数据量: {len(data.values)}")

        return "\n".join(lines)

    def _render_timeline(self, data: ChartData) -> str:
        """时间线"""
        lines = [f"📅 {data.title}", ""]

        lines.append("─" * self.width)

        for i, (label, val) in enumerate(zip(data.labels, data.values)):
            # 判断节点类型
            if i == 0:
                node = "🚀"
            elif i == len(data.labels) - 1:
                node = "🎯"
            elif val == max(data.values):
                node = "⭐"
            else:
                node = "●"

            lines.append(f"{node} {label}: {val:.1f}{data.unit}")

            if i < len(data.labels) - 1:
                lines.append("│")

        lines.append("─" * self.width)

        return "\n".join(lines)

    def _render_bar(self, data: ChartData) -> str:
        """柱状图"""
        lines = [f"📊 {data.title}", ""]

        max_val = max(data.values) if data.values else 1

        for label, val in zip(data.labels, data.values):
            bar_len = int(val / max_val * (self.width - 10))
            bar = "█" * bar_len
            lines.append(f"{label:8s} │{bar} {val:.1f}{data.unit}")

        return "\n".join(lines)

    def _render_pie(self, data: ChartData) -> str:
        """饼图（文本版）"""
        lines = [f"🥧 {data.title}", ""]

        total = sum(data.values)
        if total == 0:
            return "暂无数据"

        # 使用文字描述代替真实饼图
        for label, val in zip(data.labels, data.values):
            percentage = val / total * 100
            bar_len = int(percentage / 5)  # 每5%一个字符
            bar = "■" * bar_len
            lines.append(f"{label:8s} {bar} {percentage:.1f}%")

        return "\n".join(lines)


def render_chart(data: ChartData, chart_type: ChartType = None) -> str:
    """便捷函数：渲染图表"""
    generator = ChartGenerator()
    return generator.generate(data, chart_type)


def quick_trend_chart(values: List[float], labels: List[str] = None, title: str = "") -> str:
    """快速生成趋势图"""
    if labels is None:
        labels = [f"第{i+1}期" for i in range(len(values))]

    data = ChartData(labels=labels, values=values, title=title)
    return render_chart(data, ChartType.TREND)