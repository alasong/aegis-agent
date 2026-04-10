"""
EmotionalIntelligence - 情绪智能模块

情绪检测、语气调整、个性化响应
"""

from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from enum import Enum
import re


class EmotionType(Enum):
    """情绪类型"""
    ANXIOUS = "焦虑"      # 焦虑、担心
    EXCITED = "兴奋"      # 兴奋、期待
    CONFUSED = "困惑"     # 困惑、迷茫
    TIRED = "疲惫"        # 疲惫、疲惫
    CURIOUS = "好奇"      # 好奇、求知
    FRUSTRATED = "挫败"   # 挫败、不满
    NEUTRAL = "中性"      # 中性、平静


@dataclass
class EmotionalContext:
    """情绪上下文"""
    primary_emotion: EmotionType
    intensity: float  # 0-1
    confidence: float
    keywords: List[str]


class EmotionalIntelligence:
    """情绪智能模块"""

    # 情绪关键词映射
    EMOTION_KEYWORDS = {
        EmotionType.ANXIOUS: [
            "担心", "焦虑", "害怕", "紧张", "不安", "压力", "忧虑",
            "worried", "anxious", "nervous", "stress"
        ],
        EmotionType.EXCITED: [
            "兴奋", "期待", "激动", "迫不及待", "开心", "太好了",
            "excited", "looking forward", "can't wait"
        ],
        EmotionType.CONFUSED: [
            "困惑", "迷茫", "不懂", "不明白", "怎么回事", "为什么",
            "confused", "don't understand", "what do you mean"
        ],
        EmotionType.TIRED: [
            "累", "疲惫", "倦怠", "没精神", "烦", "不想",
            "tired", "exhausted", "bored"
        ],
        EmotionType.CURIOUS: [
            "好奇", "想知道", "探索", "研究", "了解", "学习",
            "curious", "want to know", "explore", "learn"
        ],
        EmotionType.FRUSTRATED: [
            "烦", "恼火", "不满", "失望", "沮丧", "失败",
            "frustrated", "disappointed", "annoyed"
        ]
    }

    # 语气调整配置
    TONE_CONFIG = {
        EmotionType.ANXIOUS: {
            "style": "安心、具体、有方案",
            "openers": ["理解您的担心，", "别担心，", "让我帮您理清思路，"],
            "structure": "先给出明确结论，再提供详细方案，最后给出安心保证",
            "avoid": ["可能", "也许", "不确定"]
        },
        EmotionType.EXCITED: {
            "style": "共鸣、扩展、更多可能性",
            "openers": ["太棒了！", "这个方向很有潜力！", "让我给您更多想法，"],
            "structure": "先肯定兴奋点，再扩展更多可能，最后邀请行动",
            "avoid": ["但是", "不过", "需要谨慎"]
        },
        EmotionType.CONFUSED: {
            "style": "清晰、结构化、举例",
            "openers": ["让我用简单的话解释：", "这个问题可以这样理解：", "分三步来看："],
            "structure": "先给核心概念，再分步解释，最后用例子巩固",
            "avoid": ["复杂", "深入", "技术细节"]
        },
        EmotionType.TIRED: {
            "style": "简洁、直接、关键信息",
            "openers": ["简单来说：", "核心要点：", "一句话总结："],
            "structure": "先给结论，再给最关键的3点，避免冗余",
            "avoid": ["详细", "全面", "深入分析"]
        },
        EmotionType.CURIOUS: {
            "style": "深度、扩展、有趣细节",
            "openers": ["这个问题很有意思！", "让我从多个角度来探讨：", "深入来看："],
            "structure": "先给出核心答案，再扩展背景，最后提供延伸阅读",
            "avoid": ["简单来说", "一句话", "快速"]
        },
        EmotionType.FRUSTRATED: {
            "style": "共情、解决方案、希望",
            "openers": ["我理解您的感受，", "这个问题确实让人头疼，", "让我帮您找到突破口："],
            "structure": "先共情，再分析问题根源，最后给具体解决方案",
            "avoid": ["应该", "可以试试", "建议"]
        }
    }

    def detect_emotion(self, user_input: str) -> EmotionalContext:
        """
        检测情绪

        Args:
            user_input: 用户输入

        Returns:
            EmotionalContext: 情绪上下文
        """
        input_lower = user_input.lower()
        detected = {}
        matched_keywords = []

        for emotion, keywords in self.EMOTION_KEYWORDS.items():
            matches = [kw for kw in keywords if kw in input_lower]
            if matches:
                detected[emotion] = len(matches) / len(keywords)
                matched_keywords.extend(matches)

        if not detected:
            return EmotionalContext(
                primary_emotion=EmotionType.NEUTRAL,
                intensity=0.5,
                confidence=0.8,
                keywords=[]
            )

        # 找出主要情绪
        primary = max(detected.keys(), key=lambda e: detected[e])
        intensity = detected[primary]
        confidence = min(0.9, intensity + 0.3)

        return EmotionalContext(
            primary_emotion=primary,
            intensity=intensity,
            confidence=confidence,
            keywords=matched_keywords
        )

    def adjust_tone(self, response: str, emotion: EmotionType) -> str:
        """
        调整语气

        Args:
            response: 原始响应
            emotion: 情绪类型

        Returns:
            str: 调整后的响应
        """
        config = self.TONE_CONFIG.get(emotion, self.TONE_CONFIG[EmotionType.NEUTRAL])

        # 选择开场白
        import random
        opener = random.choice(config["openers"])

        # 避免的词汇
        for word in config.get("avoid", []):
            response = response.replace(word, "")

        # 添加开场白
        if not response.startswith(opener):
            response = f"{opener}\n\n{response}"

        return response

    def personalize(self, response: str, user_context: Dict = None) -> str:
        """
        个性化响应

        Args:
            response: 原始响应
            user_context: 用户上下文（兴趣、历史等）

        Returns:
            str: 个性化后的响应
        """
        if not user_context:
            return response

        # 根据用户偏好调整
        if user_context.get("prefers_concise"):
            # 提取核心要点
            sentences = response.split("。")
            if len(sentences) > 5:
                response = "。".join(sentences[:3]) + "。"

        if user_context.get("interests"):
            interests = user_context["interests"]
            # 可以在响应中关联用户兴趣
            if any(interest.lower() in response.lower() for interest in interests):
                response += "\n\n✨ 这与您关注的内容相关！"

        return response

    def add_empathy(self, response: str, emotion: EmotionType) -> str:
        """添加共情"""
        empathy_phrases = {
            EmotionType.ANXIOUS: "我理解您的担心，这是很正常的反应。",
            EmotionType.FRUSTRATED: "遇到这种情况确实让人沮丧，您的感受完全可以理解。",
            EmotionType.CONFUSED: "这个问题确实比较复杂，让我帮您理清思路。",
            EmotionType.TIRED: "理解您可能已经花费了不少精力，我会尽量简洁。",
            EmotionType.EXCITED: "看到您这么有热情，我也很受感染！",
            EmotionType.CURIOUS: "您的好奇心是学习的最大动力！"
        }

        phrase = empathy_phrases.get(emotion)
        if phrase:
            return f"{phrase}\n\n{response}"

        return response


def detect_and_adjust(user_input: str, response: str) -> str:
    """便捷函数：检测情绪并调整响应"""
    ei = EmotionalIntelligence()
    context = ei.detect_emotion(user_input)
    adjusted = ei.adjust_tone(response, context.primary_emotion)
    return ei.add_empathy(adjusted, context.primary_emotion)