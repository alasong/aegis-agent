"""
SurpriseEngine - 惊喜创意引擎

意外发现、反向洞察、隐藏关联、超出预期的输出
"""

from typing import List, Dict, Any, Optional
import random


class SurpriseEngine:
    """惊喜创意引擎"""

    def __init__(self):
        # 意外事实库
        self.surprise_facts = {
            "AI": [
                "AI每天产生的数据量超过人类历史上所有图书的总和",
                "最先进的AI模型参数量已超过人脑神经元数量",
                "AI在创意领域的表现已经开始超越人类平均水平"
            ],
            "科技": [
                "摩尔定律的终结可能带来计算范式的革命性变化",
                "量子计算可能在5年内突破经典计算机的极限",
                "开源技术正在颠覆传统软件商业模式"
            ],
            "商业": [
                "失败公司的平均寿命正在缩短，从33年降到12年",
                "数字化转型失败率高达70%，但成功者回报率超300%",
                "小团队的创新效率是大公司的3倍以上"
            ]
        }

        # 反直觉洞察
        self.counter_intuitive = {
            "效率": "追求极致效率反而可能降低创新力",
            "增长": "快速增长往往伴随着更大的崩溃风险",
            "规划": "过度规划会限制应对不确定性的能力",
            "竞争": "最激烈的竞争往往出现在即将颠覆的行业"
        }

        # 跨领域关联
        self.cross_domain = [
            ("生物学", "计算机", "神经网络的设计灵感来自生物神经元，但现在AI架构已经超越了生物学限制"),
            ("经济学", "物理学", "市场波动的数学模型与物理学中的湍流理论惊人地相似"),
            ("心理学", "AI", "AI的学习过程与人类婴儿的学习机制有深刻的一致性"),
            ("音乐", "数学", "音乐的和声规律可以用精确的数学公式表达"),
        ]

    def add_surprise(self, response: str, topic: str = "", user_interests: List[str] = None) -> str:
        """
        添加惊喜元素

        Args:
            response: 原始响应
            topic: 主题
            user_interests: 用户兴趣

        Returns:
            str: 添加惊喜后的响应
        """
        # 随机选择惊喜类型
        surprise_type = random.choice([
            "surprising_fact",
            "counter_intuitive",
            "hidden_connection",
            "unexpected_question"
        ])

        if surprise_type == "surprising_fact":
            surprise = self._get_surprising_fact(topic)
        elif surprise_type == "counter_intuitive":
            surprise = self._get_counter_intuitive(topic)
        elif surprise_type == "hidden_connection":
            surprise = self._get_hidden_connection(user_interests or [], topic)
        else:
            surprise = self._get_unexpected_question(topic)

        if surprise:
            return response + f"\n\n{surprise}"

        return response

    def _get_surprising_fact(self, topic: str) -> Optional[str]:
        """获取意外事实"""
        # 匹配关键词
        for key, facts in self.surprise_facts.items():
            if key.lower() in topic.lower():
                fact = random.choice(facts)
                return f"💡 **意外发现**：{fact}"

        # 默认返回一个通用惊喜
        general_facts = [
            "世界上第一个程序员是女性（Ada Lovelace）",
            "你正在阅读的这段文字，AI只用了0.3秒生成",
            "每天产生的数据量相当于每人创造2.5GB"
        ]
        return f"💡 **小知识**：{random.choice(general_facts)}"

    def _get_counter_intuitive(self, topic: str) -> Optional[str]:
        """获取反直觉洞察"""
        for key, insight in self.counter_intuitive.items():
            if key in topic:
                return f"🤔 **反直觉思考**：{insight}"

        # 默认反直觉
        return "🤔 **思考**：有时候，最好的策略是反其道而行之。"

    def _get_hidden_connection(self, interests: List[str], topic: str) -> Optional[str]:
        """发现隐藏关联"""
        for domain1, domain2, connection in self.cross_domain:
            if domain1 in topic or domain2 in topic:
                return f"🔗 **跨界发现**：{connection}"

        if interests:
            # 尝试关联用户兴趣
            interest = random.choice(interests)
            return f"🔗 **有趣关联**：{interest}与你当前的问题可能有意想不到的联系。"

        return None

    def _get_unexpected_question(self, topic: str) -> str:
        """提出意外问题"""
        questions = [
            f"如果{topic}完全相反，会发生什么？",
            f"为什么现在才讨论{topic}，而不是5年前或5年后？",
            f"谁最受益于{topic}的现状？谁最受损？",
            f"{topic}最被忽视的方面是什么？",
            f"如果你的竞争对手正在研究{topic}，你该怎么办？"
        ]
        return f"❓ **延伸思考**：{random.choice(questions)}"

    def generate_creative_alternative(self, topic: str) -> List[str]:
        """生成创意替代方案"""
        alternatives = [
            f"方案A（常规）：标准做法，稳健但平庸",
            f"方案B（激进）：大胆突破，高风险高回报",
            f"方案C（反向）：与主流相反，可能出奇制胜",
            f"方案D（跨界）：借鉴其他领域的成功经验"
        ]
        return alternatives

    def add_story_element(self, response: str) -> str:
        """添加故事元素"""
        story_prompts = [
            "\n\n📖 **真实案例**：这个策略在XX公司曾帮助他们在6个月内实现了300%的增长...",
            "\n\n🎯 **关键时刻**：历史告诉我们，转折点往往出现在看似最困难的时期...",
            "\n\n🌟 **启示**：正如一句话所说：'未来属于那些相信梦想之美的人'..."
        ]
        return response + random.choice(story_prompts)


def add_surprise_element(response: str, topic: str = "") -> str:
    """便捷函数：添加惊喜元素"""
    engine = SurpriseEngine()
    return engine.add_surprise(response, topic)