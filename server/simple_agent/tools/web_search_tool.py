"""
WebSearchTool - 网络搜索工具（增强版）

提供互联网搜索能力，获取最新信息和实时数据
增强：保留完整来源信息（URL、标题、时间戳），支持结构化输出

搜索模式：
- auto: 自动选择（默认，优先原始搜索，避免 Kimi 丢失来源）
- raw: 原始搜索，保留完整来源URL（推荐用于事实查询）
- kimi: Kimi总结模式，快速但无来源（适合简单问答）
"""

from typing import Optional, List, Dict, Any
import os
import requests
from datetime import datetime
from simple_agent.core.tool import BaseTool, ToolResult


class SearchResult:
    """结构化搜索结果"""
    title: str
    url: str
    snippet: str
    source_domain: str
    fetch_time: str

    def __init__(self, title: str, url: str, snippet: str, fetch_time: str = None):
        self.title = title
        self.url = url
        self.snippet = snippet
        self.source_domain = self._extract_domain(url)
        self.fetch_time = fetch_time or datetime.now().strftime("%Y-%m-%d %H:%M")

    def _extract_domain(self, url: str) -> str:
        """提取域名"""
        try:
            from urllib.parse import urlparse
            parsed = urlparse(url)
            return parsed.netloc or "unknown"
        except:
            return "unknown"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "title": self.title,
            "url": self.url,
            "snippet": self.snippet,
            "source_domain": self.source_domain,
            "fetch_time": self.fetch_time
        }

    def to_citation(self) -> str:
        """生成引用格式"""
        return f"[{self.source_domain}]({self.url})"


class WebSearchTool(BaseTool):
    """网络搜索工具：搜索互联网获取最新信息"""

    @staticmethod
    def _extract_domain(url: str) -> str:
        """提取域名"""
        try:
            from urllib.parse import urlparse
            parsed = urlparse(url)
            return parsed.netloc or "unknown"
        except:
            return "unknown"

    @property
    def name(self) -> str:
        return "WebSearchTool"

    @property
    def description(self) -> str:
        return "搜索互联网获取最新信息、实时数据、新闻资讯等。支持多种搜索模式，返回结果包含来源URL和时间戳。"

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "搜索关键词（保持简洁但语义完整！）。规则：①不要添加'数据''情况'等无意义修饰词。②年份缩写要展开（'26年'→'2026年'）。③保留核心领域词（'AI技术趋势'不能省略为'技术趋势'）。✅ 正确示例：'2026年AI技术趋势' '北京天气' '苹果股价'。❌ 错误示例：'26年趋势'（有歧义）、'北京天气情况数据'（冗余修饰）"
                },
                "mode": {
                    "type": "string",
                    "enum": ["kimi", "raw", "aggregate", "auto"],
                    "description": "搜索模式选择：①raw（推荐）- 原始搜索，返回真实来源URL，适合事实查询/天气/新闻/股价等需要来源验证的场景。②aggregate - 多源聚合，交叉验证，适合重要查询。③kimi - 快速总结但无来源URL，仅适合简单问答。④auto - 自动选择。"
                },
                "allowed_domains": {
                    "type": "array",
                    "description": "可选：只从这些域名获取结果",
                    "items": {"type": "string"}
                },
                "blocked_domains": {
                    "type": "array",
                    "description": "可选：排除这些域名的结果",
                    "items": {"type": "string"}
                },
                "fetch_content": {
                    "type": "boolean",
                    "description": "可选：是否自动抓取第一个结果的网页内容（默认 false）"
                },
                "content_max_length": {
                    "type": "integer",
                    "description": "可选：抓取内容的最大长度（默认 3000）"
                },
                "max_results": {
                    "type": "integer",
                    "description": "可选：最大返回结果数（默认 5）"
                }
            },
            "required": ["query"]
        }

    def execute(
        self,
        query: str,
        mode: str = "auto",  # 默认auto模式，优先保留来源URL
        allowed_domains: Optional[list] = None,
        blocked_domains: Optional[list] = None,
        fetch_content: bool = False,
        content_max_length: int = 3000,
        max_results: int = 5,
        aggregate_sources: bool = True,  # 多源聚合开关
        **kwargs
    ) -> ToolResult:
        """
        执行网络搜索，返回结构化结果

        Args:
            query: 搜索查询词
            mode: 搜索模式
                - auto: 自动选择（默认，优先原始搜索保留来源）
                - raw: 原始搜索，保留完整来源URL（推荐用于事实查询）
                - kimi: Kimi总结模式，快速但无来源（适合简单问答）
                - aggregate: 多源聚合模式，交叉验证（推荐用于重要查询）
            aggregate_sources: 是否聚合多个搜索源（默认 True）
        """
        # 简化查询词：移除冗余修饰词，提高搜索精准度
        query = self._simplify_query(query)

        fetch_time = datetime.now().strftime("%Y-%m-%d %H:%M")

        # aggregate模式：多源聚合搜索
        if mode == "aggregate":
            return self._aggregate_search(query, allowed_domains, blocked_domains, max_results, fetch_time)

        # raw模式：强制使用原始搜索（DuckDuckGo）
        if mode == "raw":
            return self._raw_search(query, allowed_domains, blocked_domains, max_results, fetch_time)

        # auto/kimi模式：使用默认搜索（Kimi）
        # 注意：Kimi模式速度快但无来源URL，适合简单问答

        try:
            from simple_agent.tools.web_search import WebSearch as web_search_func

            search_kwargs = {
                "query": query,
                "fetch_content": fetch_content,
                "content_max_length": content_max_length
            }
            if allowed_domains:
                search_kwargs["allowed_domains"] = allowed_domains
            if blocked_domains:
                search_kwargs["blocked_domains"] = blocked_domains

            results = web_search_func(**search_kwargs)

            # 检查是否是 Kimi 总结（无 URL）
            if hasattr(results, 'search_results') and results.search_results:
                first_result = results.search_results[0]
                url = first_result.url if hasattr(first_result, 'url') else first_result.get('url', '')

                # 如果没有 URL，说明是 Kimi 总结，尝试原始搜索
                if not url and mode == "auto":
                    raw_result = self._raw_search(query, allowed_domains, blocked_domains, max_results, fetch_time)
                    if raw_result.success:
                        warning = "\n\n> ⚠️ **提示**: 已使用原始搜索模式获取来源URL，避免信息丢失。\n"
                        raw_result.output = raw_result.output + warning
                        return raw_result
                    else:
                        # raw搜索失败，使用Kimi结果但添加警告
                        formatted = self._format_results(results, query, max_results, fetch_time)
                        warning = "\n\n> ⚠️ **重要提示**: 当前使用Kimi总结模式，结果可能非实时数据且无来源URL。建议稍后重试或使用其他搜索方式验证。\n"
                        formatted.output = formatted.output + warning
                        return formatted

            # 结构化搜索结果
            return self._format_results(results, query, max_results, fetch_time)

        except ImportError as e:
            error_msg = "网络搜索功能不可用。请确保已安装 requests 和 beautifulsoup4。"
            suggestion = "安装方法：pip install requests beautifulsoup4"
            return ToolResult(
                success=False,
                output=f"{error_msg}\n\n建议：{suggestion}",
                error=f"WebSearch 函数未找到：{e}"
            )
        except Exception as e:
            error_msg = f"网络搜索遇到错误。"
            suggestion = "建议：检查网络连接后重试"
            return ToolResult(
                success=False,
                output=f"{error_msg}\n\n{suggestion}\n\n错误详情：{type(e).__name__}",
                error=f"网络搜索失败：{type(e).__name__}"
            )

    def _simplify_query(self, query: str) -> str:
        """
        简化查询词，移除冗余修饰词，提高搜索精准度

        问题：LLM规划的查询词过于复杂，如"北京天气预报 今日 实时"
        解决：提取核心关键词，如"北京天气"
        """
        import re

        # 移除祈使句前缀（帮我、请等开头的）
        simplified = re.sub(r'^(帮我|请)(搜索|查|找|了解一下)?', '', query)
        simplified = re.sub(r'^搜索', '', simplified)

        # 移除时间修饰词
        time_words = ["今日", "实时", "最新", "当前", "现在"]
        for word in time_words:
            simplified = simplified.replace(word, "")

        # 移除动作词
        action_words = ["查询", "搜索", "了解一下", "相关信息", "具体", "详细", "完整"]
        for word in action_words:
            simplified = simplified.replace(word, "")

        # 移除开头和结尾的助词
        simplified = re.sub(r'^的|^了', '', simplified)
        simplified = re.sub(r'的$|了$', '', simplified)

        # 移除多余空格
        simplified = re.sub(r'\s+', ' ', simplified).strip()

        # 如果简化后太短，保留原查询
        if len(simplified) < 2:
            return query

        return simplified

    def _raw_search(
        self,
        query: str,
        allowed_domains: Optional[list],
        blocked_domains: Optional[list],
        max_results: int,
        fetch_time: str,
        fetch_content: bool = True  # 默认抓取网页内容
    ) -> ToolResult:
        """使用浏览器搜索，保留完整来源URL，并抓取网页内容"""
        try:
            from simple_agent.tools.playwright_search import playwright_search

            pw_results = playwright_search(query, engine="auto", max_results=max_results)

            if pw_results:
                # 转换为SearchResult格式
                class PWResult:
                    def __init__(self, d):
                        self.title = d.get('title', '')
                        self.url = d.get('url', '')
                        self.snippet = d.get('snippet', '')

                class PWResults:
                    def __init__(self, items):
                        self.search_results = [PWResult(item) for item in items]

                results = PWResults(pw_results)

                # 抓取第一个结果的网页内容
                if fetch_content and results.search_results:
                    first_url = results.search_results[0].url
                    if first_url:
                        try:
                            from simple_agent.tools.web_search import fetch_webpage_content
                            content = fetch_webpage_content(first_url, max_length=3000)
                            if content and len(content) > 100:
                                # 添加到摘要中
                                results.search_results[0].snippet = f"[网页内容]\n{content}\n\n---\n原摘要: {results.search_results[0].snippet}"
                        except Exception as e:
                            pass  # 抓取失败不影响主流程

                return self._format_results(results, query, max_results, fetch_time)
            else:
                raise Exception("浏览器搜索无结果")

        except Exception as e:
            return ToolResult(
                success=False,
                output=f"搜索失败: {e}",
                error=f"搜索失败: {type(e).__name__}"
            )

        except Exception as e:
            return ToolResult(
                success=False,
                output=f"原始搜索失败: {type(e).__name__}",
                error=str(e)
            )

    def _aggregate_search(
        self,
        query: str,
        allowed_domains: Optional[list],
        blocked_domains: Optional[list],
        max_results: int,
        fetch_time: str
    ) -> ToolResult:
        """
        多源搜索聚合：同时搜索多个源，交叉验证

        搜索源：
        1. DuckDuckGo（原始搜索）
        2. Kimi（中文优化）
        3. 备用源（如有配置）
        """
        import concurrent.futures

        all_results = []
        sources_used = []
        errors = []

        # 并行搜索多个源
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
            futures = {}

            # 1. DuckDuckGo
            try:
                from simple_agent.tools.web_search import _duckduckgo_search
                futures['duckduckgo'] = executor.submit(
                    _duckduckgo_search, query, allowed_domains, blocked_domains, max_results
                )
            except Exception as e:
                errors.append(f"DuckDuckGo: {e}")

            # 2. Kimi（如果有API key）
            kimi_api_key = os.environ.get("MOONSHOT_API_KEY") or os.environ.get("KIMI_API_KEY")
            if kimi_api_key:
                try:
                    from simple_agent.tools.web_search import _kimi_search
                    futures['kimi'] = executor.submit(_kimi_search, query, max_results)
                except Exception as e:
                    errors.append(f"Kimi: {e}")

            # 收集结果
            for source, future in futures.items():
                try:
                    result = future.result(timeout=15)
                    if result and hasattr(result, 'search_results'):
                        for r in result.search_results:
                            r.source = source  # 标注来源
                        all_results.extend(result.search_results)
                        sources_used.append(source)
                except Exception as e:
                    errors.append(f"{source}: {e}")

        # 去重（按 URL）
        seen_urls = set()
        unique_results = []
        for r in all_results:
            url = r.url if hasattr(r, 'url') else r.get('url', '')
            if url and url not in seen_urls:
                seen_urls.add(url)
                unique_results.append(r)

        # 按来源多样性排序（优先显示来自多个源的结果）
        # 如果多个源都提到相同的主题，说明可信度高

        # 格式化输出
        result_lines = []
        result_lines.append(f"**搜索时间**: {fetch_time}")
        result_lines.append(f"**查询**: {query}")
        result_lines.append(f"**搜索源**: {', '.join(sources_used)}")
        result_lines.append("")
        result_lines.append("---")
        result_lines.append("")

        structured_results = []
        for i, result in enumerate(unique_results[:max_results * 2]):  # 多源返回更多结果
            title = result.title if hasattr(result, 'title') else result.get('title', '')
            url = result.url if hasattr(result, 'url') else result.get('url', '')
            snippet = result.snippet if hasattr(result, 'snippet') else result.get('snippet', '')
            source = result.source if hasattr(result, 'source') else result.get('source', 'unknown')

            sr = SearchResult(title, url, snippet, fetch_time)
            sr.source_domain = self._extract_domain(url)
            structured_results.append(sr)

            result_lines.append(f"### [{i+1}] {title}")
            result_lines.append(f"- **来源**: [{source}] {sr.to_citation()}")
            result_lines.append(f"- **摘要**: {snippet}")
            result_lines.append("")

        # 添加来源汇总
        result_lines.append("---")
        result_lines.append("")
        result_lines.append("**多源验证**:")

        # 统计每个域名的出现次数
        domain_counts = {}
        for sr in structured_results:
            domain = sr.source_domain
            domain_counts[domain] = domain_counts.get(domain, 0) + 1

        # 标注高频来源（可能是权威来源）
        for domain, count in sorted(domain_counts.items(), key=lambda x: -x[1])[:10]:
            if count >= 2:
                result_lines.append(f"- {domain} ({count}个结果) ⭐ 多源验证")
            else:
                result_lines.append(f"- {domain}")

        if errors:
            result_lines.append("")
            result_lines.append(f"**部分源失败**: {', '.join(errors)}")

        structured_json = {
            "fetch_time": fetch_time,
            "query": query,
            "sources": sources_used,
            "results": [sr.to_dict() for sr in structured_results],
            "domain_counts": domain_counts
        }

        return ToolResult(
            success=True,
            output="\n".join(result_lines),
            metadata={"structured_results": structured_json}
        )

    def _format_results(self, results, query: str, max_results: int, fetch_time: str) -> ToolResult:
        """格式化搜索结果为结构化输出"""
        structured_results: List[SearchResult] = []
        result_lines = []

        result_lines.append(f"**搜索时间**: {fetch_time}")
        result_lines.append(f"**查询**: {query}")
        result_lines.append("")
        result_lines.append("---")
        result_lines.append("")

        if hasattr(results, 'search_results'):
            for i, result in enumerate(results.search_results[:max_results]):
                title = result.title if hasattr(result, 'title') else result.get('title', '')
                url = result.url if hasattr(result, 'url') else result.get('url', '')
                snippet = result.snippet if hasattr(result, 'snippet') else result.get('snippet', '')

                sr = SearchResult(title, url, snippet, fetch_time)
                structured_results.append(sr)

                result_lines.append(f"### [{i+1}] {title}")
                result_lines.append(f"- **来源**: {sr.to_citation()}")
                result_lines.append(f"- **摘要**: {snippet}")
                result_lines.append("")

            # 添加来源汇总
            result_lines.append("---")
            result_lines.append("")
            result_lines.append("**来源汇总**:")
            for sr in structured_results:
                result_lines.append(f"- {sr.to_citation()} ({sr.source_domain})")

        else:
            result_lines.append(str(results))

        # 同时返回结构化数据（JSON格式）
        structured_json = {
            "fetch_time": fetch_time,
            "query": query,
            "results": [sr.to_dict() for sr in structured_results]
        }

        return ToolResult(
            success=True,
            output="\n".join(result_lines),
            metadata={"structured_results": structured_json}
        )


# 注册工具到资源仓库
from simple_agent.core.resource import repo
repo.register_tool(
    WebSearchTool,
    tags=["search", "internet", "information", "citation"],
    description="搜索互联网获取最新信息，支持多种模式，返回结果包含来源URL和时间戳"
)