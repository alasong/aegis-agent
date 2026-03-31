"""
ResultQualityEvaluator - 通用结果质量评估器

不针对特定问题，而是用通用维度评估任何工具的执行结果
"""

from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field
from datetime import datetime
import re


@dataclass
class QualityScore:
    """质量评分"""
    relevance: float = 0.0      # 相关性 (0-1)
    completeness: float = 0.0   # 完整性 (0-1)
    credibility: float = 0.0    # 可信度 (0-1)
    timeliness: float = 0.0     # 时效性 (0-1)

    @property
    def score(self) -> float:
        """综合评分"""
        return (self.relevance * 0.4 + self.completeness * 0.2 +
                self.credibility * 0.2 + self.timeliness * 0.2)

    @property
    def needs_retry(self) -> bool:
        """是否需要重试"""
        return self.score < 0.6

    def issues(self) -> List[str]:
        """返回问题列表"""
        issues = []
        if self.relevance < 0.5:
            issues.append("结果与查询相关性低")
        if self.completeness < 0.5:
            issues.append("结果不完整")
        if self.credibility < 0.5:
            issues.append("来源可信度低")
        if self.timeliness < 0.5:
            issues.append("数据可能过时")
        return issues


class ResultQualityEvaluator:
    """
    通用结果质量评估器

    设计原则：
    - 不针对特定问题类型
    - 使用通用评估维度
    - 可扩展到任何工具
    """

    # 权威域名列表（通用）
    CREDIBLE_DOMAINS = {
        # 天气
        "weather.com.cn", "weather.com",
        # 新闻
        "news.cn", "xinhua.net", "reuters.com", "bbc.com",
        # 学术
        "arxiv.org", "nature.com", "science.org",
        # 官方
        "gov.cn", "gov.uk", "whitehouse.gov",
        # 技术
        "github.com", "stackoverflow.com", "docs.python.org",
    }

    # 常见权威域名后缀
    CREDIBLE_SUFFIXES = (".gov", ".edu", ".org", ".ac.")

    def evaluate(
        self,
        tool_name: str,
        result: Any,
        original_query: str,
        context: Optional[Dict[str, Any]] = None
    ) -> QualityScore:
        """
        评估工具执行结果的质量

        Args:
            tool_name: 工具名称
            result: 工具执行结果 (ToolResult 或 dict)
            original_query: 原始查询
            context: 额外上下文

        Returns:
            QualityScore: 质量评分
        """
        if tool_name == "WebSearchTool":
            return self._evaluate_search_result(result, original_query)
        elif tool_name in ("GetContextTool", "GetLocationTool", "GetDateTool"):
            return self._evaluate_context_result(result)
        else:
            # 通用评估
            return self._evaluate_generic(result, original_query)

    def _evaluate_search_result(self, result: Any, original_query: str) -> QualityScore:
        """评估搜索结果质量"""
        output = getattr(result, 'output', '') or ''
        metadata = getattr(result, 'metadata', {}) or {}
        success = getattr(result, 'success', True)

        if not success:
            return QualityScore(relevance=0, completeness=0, credibility=0, timeliness=0)

        # 1. 相关性：检查结果是否包含查询关键词
        relevance = self._calc_relevance(output, original_query)

        # 2. 完整性：是否有完整的搜索结果结构
        completeness = self._calc_completeness(output, metadata)

        # 3. 可信度：来源是否权威
        credibility = self._calc_credibility(output, metadata)

        # 4. 时效性：数据是否最新
        timeliness = self._calc_timeliness(output, original_query)

        return QualityScore(
            relevance=relevance,
            completeness=completeness,
            credibility=credibility,
            timeliness=timeliness
        )

    def _evaluate_context_result(self, result: Any) -> QualityScore:
        """评估上下文工具结果"""
        output = getattr(result, 'output', '') or ''
        success = getattr(result, 'success', True)

        if not success:
            return QualityScore(relevance=0, completeness=0, credibility=0, timeliness=0)

        # 上下文工具结果通常都是可靠的
        return QualityScore(
            relevance=1.0,
            completeness=1.0 if output else 0.5,
            credibility=1.0,
            timeliness=1.0
        )

    def _evaluate_generic(self, result: Any, original_query: str) -> QualityScore:
        """通用评估"""
        output = getattr(result, 'output', '') or ''
        success = getattr(result, 'success', True)

        if not success:
            return QualityScore(relevance=0, completeness=0, credibility=0, timeliness=0)

        relevance = self._calc_relevance(output, original_query)
        completeness = 1.0 if len(output) > 100 else 0.5

        return QualityScore(
            relevance=relevance,
            completeness=completeness,
            credibility=0.7,  # 默认中等可信度
            timeliness=0.8
        )

    def _calc_relevance(self, output: str, query: str) -> float:
        """
        计算相关性

        通过关键词重叠率评估
        """
        if not output or not query:
            return 0.0

        # 提取查询关键词
        query_keywords = set(re.findall(r'[\u4e00-\u9fff\w]+', query.lower()))
        query_keywords = {k for k in query_keywords if len(k) > 1}

        if not query_keywords:
            return 0.5  # 无法判断，返回中等

        # 检查输出中包含的关键词
        output_lower = output.lower()
        matched = sum(1 for k in query_keywords if k in output_lower)

        return min(1.0, matched / len(query_keywords))

    def _calc_completeness(self, output: str, metadata: Dict) -> float:
        """
        计算完整性

        检查是否有完整的搜索结果结构
        """
        score = 0.5  # 基础分

        # 检查是否有来源信息
        if "来源" in output or "http" in output:
            score += 0.2

        # 检查是否有结构化结果
        if metadata and "structured_results" in metadata:
            results = metadata["structured_results"]
            if isinstance(results, dict) and "results" in results:
                if len(results["results"]) > 0:
                    score += 0.3

        return min(1.0, score)

    def _calc_credibility(self, output: str, metadata: Dict) -> float:
        """
        计算可信度

        检查来源是否权威
        """
        # 从输出中提取域名
        domains = set()

        # 方法1：从 metadata 提取
        if metadata and "structured_results" in metadata:
            results = metadata["structured_results"].get("results", [])
            for r in results:
                url = r.get("url", "") or r.get("source_domain", "")
                if url:
                    domain = self._extract_domain(url)
                    if domain:
                        domains.add(domain)

        # 方法2：从输出文本提取
        url_pattern = r'https?://([^\s/]+)'
        for match in re.finditer(url_pattern, output):
            domains.add(match.group(1))

        if not domains:
            return 0.5  # 无域名信息，中等可信度

        # 计算权威域名比例
        credible_count = 0
        for d in domains:
            if d in self.CREDIBLE_DOMAINS:
                credible_count += 1
            elif any(d.endswith(suffix) for suffix in self.CREDIBLE_SUFFIXES):
                credible_count += 1

        return credible_count / len(domains)

    def _calc_timeliness(self, output: str, original_query: str) -> float:
        """
        计算时效性

        检查数据是否是最新的
        """
        # 如果查询不涉及时间，时效性默认高
        time_keywords = ["今天", "今日", "最新", "当前", "实时", "现在", "今年", "预测", "趋势"]
        has_time_intent = any(kw in original_query for kw in time_keywords)

        if not has_time_intent:
            return 1.0

        # 检查输出中的日期
        current_year = datetime.now().year

        # 查找年份
        years = re.findall(r'\b(20\d{2})\b', output)
        if years:
            # 如果有当前年份，时效性高
            if str(current_year) in years:
                return 1.0
            # 如果有去年的数据，时效性中等
            if str(current_year - 1) in years:
                return 0.7
            # 更早的数据
            return 0.4

        # 未找到年份，检查是否有"最新"、"当前"等词
        if any(kw in output for kw in ["最新", "当前", "今日", "实时"]):
            return 0.8

        return 0.5

    def _extract_domain(self, url: str) -> str:
        """提取域名"""
        try:
            from urllib.parse import urlparse
            parsed = urlparse(url if url.startswith('http') else f'https://{url}')
            return parsed.netloc or ""
        except Exception:
            return ""


class RetryStrategy:
    """
    通用重试策略

    根据质量评估建议参数调整
    """

    def suggest_adjustment(
        self,
        tool_name: str,
        original_args: Dict[str, Any],
        quality: QualityScore,
        original_query: str
    ) -> Optional[Dict[str, Any]]:
        """
        建议参数调整

        Args:
            tool_name: 工具名称
            original_args: 原始参数
            quality: 质量评分
            original_query: 原始查询

        Returns:
            调整后的参数，如果不需要调整则返回 None
        """
        if tool_name == "WebSearchTool":
            return self._adjust_search_args(original_args, quality, original_query)

        return None

    def _adjust_search_args(
        self,
        args: Dict[str, Any],
        quality: QualityScore,
        original_query: str
    ) -> Optional[Dict[str, Any]]:
        """调整搜索参数"""

        new_args = args.copy()
        made_adjustment = False

        # 1. 相关性低：简化查询词
        if quality.relevance < 0.5:
            simplified = self._simplify_query(original_query)
            if simplified != args.get("query"):
                new_args["query"] = simplified
                made_adjustment = True
                print(f"[Self-Reflection] 相关性低，简化查询: {args.get('query')} → {simplified}")

        # 2. 可信度低：切换到权威模式
        if quality.credibility < 0.5:
            if args.get("mode") != "raw":
                new_args["mode"] = "raw"
                made_adjustment = True
                print(f"[Self-Reflection] 可信度低，切换到 raw 模式")

        # 3. 完整性低：增加结果数
        if quality.completeness < 0.5:
            new_args["max_results"] = min(10, args.get("max_results", 5) + 3)
            new_args["fetch_content"] = True
            made_adjustment = True
            print(f"[Self-Reflection] 完整性低，增加结果数到 {new_args['max_results']}")

        # 4. 时效性低：添加年份限定
        if quality.timeliness < 0.5:
            current_year = datetime.now().year
            query = new_args.get("query", original_query)
            if str(current_year) not in query:
                # 尝试添加年份
                new_args["query"] = f"{current_year}年 {query}"
                made_adjustment = True
                print(f"[Self-Reflection] 时效性低，添加年份限定: {new_args['query']}")

        return new_args if made_adjustment else None

    def _simplify_query(self, query: str) -> str:
        """
        简化查询词（通用策略）

        移除常见的冗余修饰词
        """
        import re

        # 移除祈使句前缀
        simplified = re.sub(r'^(帮我|请|帮我查|帮我搜索|帮我找一下)', '', query)
        simplified = re.sub(r'^搜索|^查一下|^找一下', '', simplified)

        # 移除常见修饰词
        filler_words = ["那个啥", "啥的", "什么的", "具体", "详细", "完整", "一下"]
        for word in filler_words:
            simplified = simplified.replace(word, "")

        # 移除多余空格
        simplified = re.sub(r'\s+', ' ', simplified).strip()

        return simplified if len(simplified) >= 2 else query


# 单例实例
evaluator = ResultQualityEvaluator()
retry_strategy = RetryStrategy()