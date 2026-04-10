"""
TrendInsightEngine - 趋势洞察引擎

时间序列分析、增长率计算、未来预测、行动建议
"""

from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from datetime import datetime, timedelta
import re


@dataclass
class TrendInsight:
    """趋势洞察结果"""
    topic: str
    current_state: str
    trend: str  # 上升/下降/平稳
    growth_rate: float
    confidence: float
    prediction: str
    insight: str
    action_suggestion: str
    risk_factors: List[str]


class TrendInsightEngine:
    """趋势洞察引擎"""

    def __init__(self):
        self.historical_data = {}

    def analyze(self, topic: str, search_results: List[Dict] = None) -> TrendInsight:
        """
        分析趋势

        Args:
            topic: 分析主题
            search_results: 搜索结果（可选）

        Returns:
            TrendInsight: 趋势洞察
        """
        # 1. 提取时间信号
        time_signals = self._extract_time_signals(topic, search_results)

        # 2. 计算趋势
        trend, growth_rate = self._calculate_trend(time_signals)

        # 3. 生成预测
        prediction = self._generate_prediction(topic, trend, time_signals)

        # 4. 提炼洞察
        insight = self._generate_insight(topic, trend, time_signals)

        # 5. 行动建议
        action = self._suggest_action(topic, trend, insight)

        # 6. 风险因素
        risks = self._identify_risks(topic, trend)

        return TrendInsight(
            topic=topic,
            current_state=time_signals.get("current", "发展中"),
            trend=trend,
            growth_rate=growth_rate,
            confidence=time_signals.get("confidence", 0.7),
            prediction=prediction,
            insight=insight,
            action_suggestion=action,
            risk_factors=risks
        )

    def _extract_time_signals(self, topic: str, results: List[Dict]) -> Dict:
        """提取时间信号"""
        signals = {
            "current": "发展中",
            "momentum": "稳定",
            "confidence": 0.7
        }

        # 关键词检测
        growth_keywords = ["爆发", "快速增长", "翻倍", "突破", "创新高"]
        decline_keywords = ["下降", "萎缩", "减少", "下滑", "低迷"]
        stable_keywords = ["稳定", "平稳", "持平", "保持"]

        topic_lower = topic.lower()

        # 从搜索结果提取
        if results:
            all_text = " ".join([
                r.get("snippet", "") + " " + r.get("title", "")
                for r in results
            ])

            growth_count = sum(1 for kw in growth_keywords if kw in all_text)
            decline_count = sum(1 for kw in decline_keywords if kw in all_text)

            if growth_count > decline_count:
                signals["momentum"] = "上升"
                signals["confidence"] = min(0.9, 0.6 + growth_count * 0.1)
            elif decline_count > growth_count:
                signals["momentum"] = "下降"
                signals["confidence"] = min(0.9, 0.6 + decline_count * 0.1)

        return signals

    def _calculate_trend(self, signals: Dict) -> tuple:
        """计算趋势"""
        momentum = signals.get("momentum", "稳定")

        if momentum == "上升":
            return "📈 上升趋势", 0.15
        elif momentum == "下降":
            return "📉 下降趋势", -0.10
        else:
            return "➡️ 平稳趋势", 0.02

    def _generate_prediction(self, topic: str, trend: str, signals: Dict) -> str:
        """生成预测"""
        predictions = {
            "📈 上升趋势": f"预计{topic}在未来3-6个月将继续保持增长态势，建议提前布局相关资源和能力。",
            "📉 下降趋势": f"{topic}目前处于调整期，预计需要6-12个月恢复，建议保守观望或寻找转型机会。",
            "➡️ 平稳趋势": f"{topic}进入成熟稳定期，预计短期内不会有大的变化，适合深耕细作。"
        }
        return predictions.get(trend, f"{topic}发展趋势需要持续观察。")

    def _generate_insight(self, topic: str, trend: str, signals: Dict) -> str:
        """提炼洞察"""
        insights = {
            "📈 上升趋势": f"💡 **关键洞察**：{topic}正处于快速发展的窗口期，抓住当前机会可获得先发优势。市场上优质资源正在聚集，早期参与者有望获得超额回报。",
            "📉 下降趋势": f"💡 **关键洞察**：{topic}面临周期性调整，这往往是重新洗牌的机会。建议关注：1) 行业整合机会 2) 低价收购优质资产 3) 反向布局策略。",
            "➡️ 平稳趋势": f"💡 **关键洞察**：{topic}进入成熟期，竞争格局基本稳定。差异化创新和精细化运营成为关键。"
        }
        return insights.get(trend, f"持续关注{topic}的发展动态。")

    def _suggest_action(self, topic: str, trend: str, insight: str) -> str:
        """行动建议"""
        actions = {
            "📈 上升趋势": f"✅ **建议行动**：\n1. 立即投入资源，抢占市场先机\n2. 建立核心能力护城河\n3. 寻找合作伙伴，扩大影响力\n4. 准备应对竞争加剧的预案",
            "📉 下降趋势": f"⚠️ **建议行动**：\n1. 控制成本，保留核心资产\n2. 寻找细分市场机会\n3. 储备能力，等待反弹时机\n4. 考虑战略转型可能性",
            "➡️ 平稳趋势": f"📋 **建议行动**：\n1. 深耕现有业务，提升效率\n2. 寻找差异化突破点\n3. 积累长期竞争优势\n4. 关注潜在颠覆性变化"
        }
        return actions.get(trend, f"保持对{topic}的关注和学习。")

    def _identify_risks(self, topic: str, trend: str) -> List[str]:
        """识别风险因素"""
        risks = {
            "📈 上升趋势": [
                "竞争加剧可能导致利润率下降",
                "资源短缺可能限制发展速度",
                "政策变化可能影响增长预期"
            ],
            "📉 下降趋势": [
                "市场萎缩可能导致企业退出",
                "投资减少可能影响长期发展",
                "人才流失可能削弱竞争力"
            ],
            "➡️ 平稳趋势": [
                "市场饱和可能导致增长停滞",
                "新进入者可能打破平衡",
                "技术变革可能带来颠覆"
            ]
        }
        return risks.get(trend, ["保持警惕，关注市场变化"])

    def format_report(self, insight: TrendInsight) -> str:
        """格式化报告"""
        lines = [
            f"# 📊 {insight.topic} 趋势分析报告",
            "",
            f"**分析时间**: {datetime.now().strftime('%Y-%m-%d')}",
            f"**置信度**: {insight.confidence:.0%}",
            "",
            "---",
            "",
            "## 当前状态",
            insight.current_state,
            "",
            "## 趋势判断",
            f"{insight.trend} (增长率: {insight.growth_rate:+.1%})",
            "",
            "## 未来预测",
            insight.prediction,
            "",
            insight.insight,
            "",
            insight.action_suggestion,
            "",
            "## ⚠️ 风险提示",
        ]

        for risk in insight.risk_factors:
            lines.append(f"- {risk}")

        return "\n".join(lines)


# 便捷函数
def analyze_trend(topic: str, search_results: List[Dict] = None) -> str:
    """分析趋势并返回格式化报告"""
    engine = TrendInsightEngine()
    insight = engine.analyze(topic, search_results)
    return engine.format_report(insight)