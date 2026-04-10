"""
Intent Router - 意图路由器

轻量级意图分类，无需 LLM 调用：
- simple: 简单查询，无需工具
- tool_call: 需要工具调用
- complex: 复杂任务，使用原有流程

使用关键词模式匹配进行快速分类。
"""

from dataclasses import dataclass
from typing import List, Optional


@dataclass
class IntentResult:
    """意图分类结果"""
    type: str  # "simple" | "tool_call" | "complex"
    confidence: float
    suggested_tools: List[str] = None

    def __post_init__(self):
        if self.suggested_tools is None:
            self.suggested_tools = []


class IntentRouter:
    """
    轻量级意图分类器

    使用关键词模式匹配进行快速分类，无需 LLM 调用。
    """

    def __init__(self):
        """初始化意图路由器"""
        # 简单查询模式（问候、简单问题）
        self._simple_patterns = {
            "greeting": ["你好", "hello", "hi", "您好", "hey", "嗨", "早上好", "晚上好"],
            "simple_query": [
                "是什么", "什么是", "如何", "怎么", "为什么",
                "why", "how", "what", "who", "when", "where",
                "解释", "说明", "介绍", "区别", "对比"
            ],
        }

        # 工具触发关键词
        self._tool_keywords = {
            "WebSearchTool": [
                "搜索", "search", "查", "找", "最新", "新闻", "查询",
                "查一下", "搜一下", "查找", "检索", "百度", "google"
            ],
            "BashTool": [
                "运行", "执行", "命令", "bash", "run", "execute",
                "shell", "终端", "命令行", "脚本"
            ],
            "ReadFileTool": [
                "读取", "查看", "打开", "read", "cat", "显示",
                "读一下", "看一下", "打开文件", "查看文件"
            ],
            "WriteFileTool": [
                "写入", "保存", "创建", "write", "save", "create",
                "修改文件", "编辑文件", "创建文件", "保存文件"
            ],
            "InvokeAgentTool": [
                "调用", "invoke", "委托", "交给", "让"
            ],
        }

        # 复杂任务关键词
        self._complex_keywords = [
            "分析", "设计", "实现", "重构", "优化", "完成",
            "步骤", "计划", "任务", "项目", "系统",
            "analyze", "design", "implement", "refactor", "optimize"
        ]

    def classify(self, user_input: str) -> IntentResult:
        """
        分类用户输入

        Args:
            user_input: 用户输入文本

        Returns:
            IntentResult: 分类结果
        """
        if not user_input or not user_input.strip():
            return IntentResult(type="simple", confidence=0.5)

        input_lower = user_input.lower()
        input_len = len(user_input)

        # 1. 检测问候语
        for pattern in self._simple_patterns["greeting"]:
            if pattern in input_lower:
                return IntentResult(type="simple", confidence=0.95)

        # 2. 检测工具触发词
        tool_matches = self._detect_tool_hints(user_input)
        if tool_matches:
            return IntentResult(
                type="tool_call",
                confidence=0.8,
                suggested_tools=tool_matches
            )

        # 3. 检测简单查询（短文本 + 查询词）
        if input_len < 100:
            for pattern in self._simple_patterns["simple_query"]:
                if pattern in input_lower:
                    # 如果同时有复杂关键词，降级为 complex
                    for complex_kw in self._complex_keywords:
                        if complex_kw in input_lower:
                            return IntentResult(type="complex", confidence=0.7)
                    return IntentResult(type="simple", confidence=0.9)

        # 4. 检测复杂任务
        complex_score = sum(1 for kw in self._complex_keywords if kw in input_lower)
        if complex_score >= 2 or input_len > 200:
            return IntentResult(type="complex", confidence=0.8)

        # 5. 默认：简单任务
        return IntentResult(type="simple", confidence=0.6)

    def _detect_tool_hints(self, user_input: str) -> List[str]:
        """
        检测工具触发词

        Args:
            user_input: 用户输入

        Returns:
            匹配的工具列表
        """
        input_lower = user_input.lower()
        hints = []

        for tool_name, keywords in self._tool_keywords.items():
            for keyword in keywords:
                if keyword in input_lower:
                    hints.append(tool_name)
                    break  # 每个工具只添加一次

        return hints

    def get_stats(self) -> dict:
        """获取路由器统计信息"""
        return {
            "simple_patterns": sum(len(v) for v in self._simple_patterns.values()),
            "tool_keywords": sum(len(v) for v in self._tool_keywords.values()),
            "complex_keywords": len(self._complex_keywords)
        }