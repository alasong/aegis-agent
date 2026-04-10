"""
ExpertKnowledgeSystem - 专家知识系统

行业专家Prompt、领域深度分析模板
"""

from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from enum import Enum


class ExpertDomain(Enum):
    """专家领域"""
    TECHNOLOGY = "技术专家"
    BUSINESS = "商业专家"
    FINANCE = "金融专家"
    MARKETING = "营销专家"
    PRODUCT = "产品专家"
    AI = "AI专家"
    STARTUP = "创业专家"
    CAREER = "职业发展专家"


@dataclass
class ExpertProfile:
    """专家画像"""
    domain: ExpertDomain
    name: str
    background: str
    perspective: str
    frameworks: List[str]
    key_questions: List[str]
    avoid_patterns: List[str]


class ExpertKnowledgeSystem:
    """专家知识系统"""

    def __init__(self):
        self.experts = self._initialize_experts()

    def _initialize_experts(self) -> Dict[ExpertDomain, ExpertProfile]:
        """初始化专家库"""
        return {
            ExpertDomain.TECHNOLOGY: ExpertProfile(
                domain=ExpertDomain.TECHNOLOGY,
                name="技术架构师",
                background="15年技术架构经验，主导过多个千万级用户系统",
                perspective="技术选型要考虑团队能力、业务阶段、长期演进",
                frameworks=[
                    "技术债务评估矩阵",
                    "架构决策记录(ADR)",
                    "演进式架构设计",
                    "技术雷达评估"
                ],
                key_questions=[
                    "这个技术选择3年后会怎样？",
                    "团队学习成本是否合理？",
                    "是否过早优化？",
                    "扩展性和复杂度的平衡点在哪？"
                ],
                avoid_patterns=[
                    "盲目追求新技术",
                    "忽视团队能力",
                    "过度设计"
                ]
            ),

            ExpertDomain.BUSINESS: ExpertProfile(
                domain=ExpertDomain.BUSINESS,
                name="商业战略顾问",
                background="麦肯锡背景，专注商业模式创新和增长战略",
                perspective="商业模式的核心是价值创造、传递、获取的闭环",
                frameworks=[
                    "商业模式画布",
                    "价值主张设计",
                    "蓝海战略",
                    "增长飞轮模型"
                ],
                key_questions=[
                    "客户的真实痛点是什么？",
                    "护城河在哪里？",
                    "如何实现网络效应？",
                    "盈利模式可持续吗？"
                ],
                avoid_patterns=[
                    "只关注收入忽视成本",
                    "忽视竞争动态",
                    "过度依赖单一客户"
                ]
            ),

            ExpertDomain.AI: ExpertProfile(
                domain=ExpertDomain.AI,
                name="AI研究员",
                background="顶级AI实验室研究员，关注前沿技术和实际应用",
                perspective="AI的价值在于解决实际问题，而非炫技",
                frameworks=[
                    "AI能力评估矩阵",
                    "人机协作设计",
                    "AI伦理审查框架",
                    "技术-商业匹配模型"
                ],
                key_questions=[
                    "这个AI应用是否解决了真实问题？",
                    "AI的边界和失败模式是什么？",
                    "数据质量和隐私如何保障？",
                    "如何评估AI的实际效果？"
                ],
                avoid_patterns=[
                    "为AI而AI",
                    "忽视数据质量",
                    "过度承诺能力"
                ]
            ),

            ExpertDomain.STARTUP: ExpertProfile(
                domain=ExpertDomain.STARTUP,
                name="连续创业者",
                background="成功创业3次，失败2次，深谙创业陷阱",
                perspective="创业是验证假设的过程，速度和资源效率决定生死",
                frameworks=[
                    "精益创业方法论",
                    "MVP验证框架",
                    "PMF诊断工具",
                    "增长黑客策略"
                ],
                key_questions=[
                    "最关键的一个假设是什么？",
                    "如何用最小成本验证？",
                    "什么情况下应该转型？",
                    "现金流能支撑多久？"
                ],
                avoid_patterns=[
                    "过度追求完美",
                    "忽视现金流",
                    "创始人自嗨"
                ]
            ),

            ExpertDomain.CAREER: ExpertProfile(
                domain=ExpertDomain.CAREER,
                name="职业发展教练",
                background="前大厂HRD，辅导过500+职业转型",
                perspective="职业发展是能力、兴趣、市场的三方平衡",
                frameworks=[
                    "职业锚模型",
                    "T型人才发展",
                    "能力迁移矩阵",
                    "影响力扩展模型"
                ],
                key_questions=[
                    "3年后你想成为什么样的人？",
                    "你的不可替代性在哪里？",
                    "是否在舒适区太久？",
                    "如何扩大影响力？"
                ],
                avoid_patterns=[
                    "只关注薪资",
                    "忽视长期发展",
                    "被动等待机会"
                ]
            )
        }

    def get_expert(self, domain: ExpertDomain) -> ExpertProfile:
        """获取专家"""
        return self.experts.get(domain)

    def get_expert_prompt(self, domain: ExpertDomain, task: str) -> str:
        """
        生成专家Prompt

        Args:
            domain: 专家领域
            task: 任务描述

        Returns:
            str: 专家视角的Prompt
        """
        expert = self.get_expert(domain)
        if not expert:
            return task

        prompt = f"""你现在是一位{expert.name}。

背景：{expert.background}

分析视角：{expert.perspective}

核心框架：
{chr(10).join(f"- {f}" for f in expert.frameworks)}

在回答以下问题时，请：
1. 使用你的专业框架进行分析
2. 提出关键追问
3. 给出专业建议
4. 避免常见误区

避免的模式：
{chr(10).join(f"- {p}" for p in expert.avoid_patterns)}

---

问题/任务：{task}

请以{expert.name}的视角，给出深度分析和建议："""

        return prompt

    def detect_domain(self, query: str) -> ExpertDomain:
        """
        检测查询所属领域

        Args:
            query: 用户查询

        Returns:
            ExpertDomain: 专家领域
        """
        query_lower = query.lower()

        domain_keywords = {
            ExpertDomain.TECHNOLOGY: [
                "架构", "技术", "代码", "系统", "框架", "性能", "微服务"
            ],
            ExpertDomain.BUSINESS: [
                "商业模式", "盈利", "增长", "竞争", "战略", "市场"
            ],
            ExpertDomain.FINANCE: [
                "投资", "股票", "基金", "财务", "估值", "融资"
            ],
            ExpertDomain.MARKETING: [
                "营销", "推广", "获客", "品牌", "转化", "流量"
            ],
            ExpertDomain.PRODUCT: [
                "产品", "需求", "用户", "体验", "功能", "MVP"
            ],
            ExpertDomain.AI: [
                "AI", "人工智能", "机器学习", "大模型", "自动化", "智能"
            ],
            ExpertDomain.STARTUP: [
                "创业", "startup", "融资", "合伙人", "BP", "商业化"
            ],
            ExpertDomain.CAREER: [
                "职业", "跳槽", "晋升", "转行", "面试", "职业规划"
            ]
        }

        for domain, keywords in domain_keywords.items():
            if any(kw in query_lower for kw in keywords):
                return domain

        return ExpertDomain.TECHNOLOGY  # 默认

    def analyze_with_expert(self, query: str, domain: ExpertDomain = None) -> str:
        """
        用专家视角分析

        Args:
            query: 用户查询
            domain: 指定领域（可选）

        Returns:
            str: 专家分析Prompt
        """
        if domain is None:
            domain = self.detect_domain(query)

        return self.get_expert_prompt(domain, query)


def get_expert_analysis(query: str) -> str:
    """便捷函数：获取专家分析Prompt"""
    system = ExpertKnowledgeSystem()
    return system.analyze_with_expert(query)