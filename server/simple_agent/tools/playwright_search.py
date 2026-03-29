"""
Browser Search - 浏览器搜索（轻量级实现）

使用requests进行搜索，无需安装浏览器
支持: Google, Bing, DuckDuckGo, Baidu
"""

import requests
from typing import Optional, List, Dict, Any
from dataclasses import dataclass
from datetime import datetime
import re
import time
from urllib.parse import quote_plus, urlparse


@dataclass
class BrowserSearchResult:
    """浏览器搜索结果"""
    title: str
    url: str
    snippet: str
    source: str
    rank: int


class RequestsSearch:
    """基于requests的轻量级搜索"""

    def __init__(self, timeout: int = 15):
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive",
        })

    def search_google(self, query: str, max_results: int = 5) -> List[BrowserSearchResult]:
        """Google搜索（通过requests）"""
        results = []
        url = f"https://www.google.com/search?q={quote_plus(query)}&num={max_results * 2}"

        try:
            resp = self.session.get(url, timeout=self.timeout)
            if resp.status_code != 200:
                return results

            # 简单解析HTML
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(resp.text, 'html.parser')

            for i, div in enumerate(soup.select('div.g')[:max_results * 2]):
                try:
                    title_elem = div.select_one('h3')
                    link_elem = div.select_one('a')
                    snippet_elem = div.select_one('div[data-sncf], div.VwiC3b, span.aCOpRe')

                    if title_elem and link_elem:
                        href = link_elem.get('href', '')
                        if href.startswith('/url?q='):
                            href = href.split('/url?q=')[1].split('&')[0]

                        results.append(BrowserSearchResult(
                            title=title_elem.get_text(strip=True),
                            url=href,
                            snippet=snippet_elem.get_text(strip=True)[:500] if snippet_elem else "",
                            source="Google",
                            rank=len(results) + 1
                        ))

                        if len(results) >= max_results:
                            break
                except Exception:
                    continue

        except Exception as e:
            print(f"Google搜索失败: {e}")

        return results

    def search_bing(self, query: str, max_results: int = 5) -> List[BrowserSearchResult]:
        """Bing搜索"""
        results = []
        url = f"https://www.bing.com/search?q={quote_plus(query)}&count={max_results * 2}"

        try:
            resp = self.session.get(url, timeout=self.timeout)
            if resp.status_code != 200:
                return results

            from bs4 import BeautifulSoup
            soup = BeautifulSoup(resp.text, 'html.parser')

            for item in soup.select('li.b_algo')[:max_results * 2]:
                try:
                    title_elem = item.select_one('h2 a')
                    snippet_elem = item.select_one('p, .b_caption p')

                    if title_elem:
                        results.append(BrowserSearchResult(
                            title=title_elem.get_text(strip=True),
                            url=title_elem.get('href', ''),
                            snippet=snippet_elem.get_text(strip=True)[:500] if snippet_elem else "",
                            source="Bing",
                            rank=len(results) + 1
                        ))

                        if len(results) >= max_results:
                            break
                except Exception:
                    continue

        except Exception as e:
            print(f"Bing搜索失败: {e}")

        return results

    def search_baidu(self, query: str, max_results: int = 5) -> List[BrowserSearchResult]:
        """百度搜索"""
        results = []
        url = f"https://www.baidu.com/s?wd={quote_plus(query)}&rn={max_results * 2}"

        try:
            resp = self.session.get(url, timeout=self.timeout)
            if resp.status_code != 200:
                return results

            from bs4 import BeautifulSoup
            soup = BeautifulSoup(resp.text, 'html.parser')

            for item in soup.select('div.result')[:max_results * 2]:
                try:
                    title_elem = item.select_one('h3 a')
                    snippet_elem = item.select_one('div.c-abstract, div.c-span-last p')

                    if title_elem:
                        results.append(BrowserSearchResult(
                            title=title_elem.get_text(strip=True),
                            url=title_elem.get('href', ''),
                            snippet=snippet_elem.get_text(strip=True)[:500] if snippet_elem else "",
                            source="Baidu",
                            rank=len(results) + 1
                        ))

                        if len(results) >= max_results:
                            break
                except Exception:
                    continue

        except Exception as e:
            print(f"百度搜索失败: {e}")

        return results

    def search(
        self,
        query: str,
        engine: str = "auto",
        max_results: int = 5
    ) -> List[BrowserSearchResult]:
        """
        执行搜索

        Args:
            query: 搜索查询
            engine: 搜索引擎 (google, bing, baidu, auto)
            max_results: 最大结果数

        Returns:
            搜索结果列表
        """
        if engine == "google":
            return self.search_google(query, max_results)
        elif engine == "bing":
            return self.search_bing(query, max_results)
        elif engine == "baidu":
            return self.search_baidu(query, max_results)
        else:
            # auto模式：依次尝试多个引擎
            for eng in ["google", "bing", "baidu"]:
                try:
                    results = getattr(self, f"search_{eng}")(query, max_results)
                    if results:
                        return results
                except Exception:
                    continue
            return []


def playwright_search(
    query: str,
    engine: str = "auto",
    max_results: int = 5,
    headless: bool = True
) -> List[Dict[str, Any]]:
    """
    同步接口：浏览器搜索（轻量级requests实现）

    Args:
        query: 搜索查询
        engine: 搜索引擎 (google, bing, baidu, auto)
        max_results: 最大结果数
        headless: 兼容参数，无实际作用

    Returns:
        搜索结果列表
    """
    try:
        searcher = RequestsSearch()
        results = searcher.search(query, engine, max_results)
        return [r.__dict__ for r in results]
    except Exception as e:
        print(f"浏览器搜索失败: {e}")
        return []


# 便捷函数
def search_google(query: str, max_results: int = 5) -> List[Dict[str, Any]]:
    """Google搜索（便捷接口）"""
    return playwright_search(query, "google", max_results)


def search_bing(query: str, max_results: int = 5) -> List[Dict[str, Any]]:
    """Bing搜索（便捷接口）"""
    return playwright_search(query, "bing", max_results)


def search_baidu(query: str, max_results: int = 5) -> List[Dict[str, Any]]:
    """百度搜索（便捷接口）"""
    return playwright_search(query, "baidu", max_results)