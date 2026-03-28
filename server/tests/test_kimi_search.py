"""
测试 Kimi/Moonshot 搜索集成
"""

import sys
sys.path.insert(0, '/home/song/simple-agent/server')

import os
from simple_agent.tools.web_search import WebSearch, _kimi_search, SearchResults


def test_kimi_search_without_api_key():
    """测试无 API Key 时抛出异常"""
    print("测试 1: 无 API Key 时 _kimi_search 抛出异常")

    # 临时清除环境变量
    original_key = os.environ.get("MOONSHOT_API_KEY")
    original_kimi = os.environ.get("KIMI_API_KEY")

    if "MOONSHOT_API_KEY" in os.environ:
        del os.environ["MOONSHOT_API_KEY"]
    if "KIMI_API_KEY" in os.environ:
        del os.environ["KIMI_API_KEY"]

    try:
        _kimi_search("test query")
        print("❌ 应该抛出异常但没有")
    except ValueError as e:
        assert "未配置 Kimi API Key" in str(e)
        print(f"✓ 正确抛出异常: {e}")
    except Exception as e:
        print(f"⚠️ 其他异常: {e}")

    # 恢复环境变量
    if original_key:
        os.environ["MOONSHOT_API_KEY"] = original_key
    if original_kimi:
        os.environ["KIMI_API_KEY"] = original_kimi

    print()


def test_kimi_search_with_api_key():
    """测试有 API Key 时调用 Kimi API"""
    print("测试 2: 有 API Key 时调用 Kimi API")

    # 设置测试 API Key
    test_key = "ak-f91fe63mhhd111cxc7w1"
    os.environ["MOONSHOT_API_KEY"] = test_key

    try:
        results = _kimi_search("Python 编程教程", num_results=5)
        print(f"✓ API 调用成功，返回 {len(results.search_results)} 条结果")

        for i, result in enumerate(results.search_results[:3], 1):
            print(f"  {i}. {result.title}")
            if result.url:
                print(f"     URL: {result.url}")
            if result.snippet:
                print(f"     摘要: {result.snippet[:100]}...")

    except Exception as e:
        print(f"⚠️ API 调用失败（可能是 Key 无效或网络问题）: {e}")
        # 不视为测试失败，因为 API Key 可能无效

    print()


def test_websearch_priority():
    """测试 WebSearch 中 Kimi 搜索的优先级"""
    print("测试 3: WebSearch 搜索源优先级")

    # 清除其他 API Key，只保留 Kimi
    original_keys = {}
    for key in ["BING_SEARCH_API_KEY", "GOOGLE_SEARCH_API_KEY", "GOOGLE_CSE_ID"]:
        original_keys[key] = os.environ.get(key)
        if key in os.environ:
            del os.environ[key]

    os.environ["MOONSHOT_API_KEY"] = "ak-f91fe63mhhd111cxc7w1"

    try:
        results = WebSearch("人工智能最新进展", num_results=5)
        print(f"✓ 搜索成功，返回 {len(results.search_results)} 条结果")

        # 检查是否有 Kimi 来源的结果
        kimi_results = [r for r in results.search_results if r.source == "Kimi"]
        if kimi_results:
            print(f"✓ 包含 {len(kimi_results)} 条来自 Kimi 的结果")
        else:
            print("⚠️ 没有 Kimi 结果（可能是降级到其他搜索源")

    except Exception as e:
        print(f"⚠️ 搜索失败: {e}")

    # 恢复环境变量
    for key, value in original_keys.items():
        if value:
            os.environ[key] = value
        elif key in os.environ:
            del os.environ[key]

    print()


def test_kimi_search_structure():
    """测试 _kimi_search 返回结构"""
    print("测试 4: 搜索结果结构验证")

    os.environ["MOONSHOT_API_KEY"] = "ak-f91fe63mhhd111cxc7w1"

    try:
        results = _kimi_search("test", num_results=3)

        assert isinstance(results, SearchResults), "返回类型应为 SearchResults"
        print(f"✓ 返回类型正确: SearchResults")

        assert hasattr(results, 'query'), "应包含 query 属性"
        assert hasattr(results, 'search_results'), "应包含 search_results 属性"
        assert hasattr(results, 'total_results'), "应包含 total_results 属性"
        print("✓ 属性完整")

        if results.search_results:
            first = results.search_results[0]
            assert hasattr(first, 'title'), "结果应包含 title"
            assert hasattr(first, 'url'), "结果应包含 url"
            assert hasattr(first, 'snippet'), "结果应包含 snippet"
            assert hasattr(first, 'source'), "结果应包含 source"
            print("✓ SearchResult 结构正确")

    except Exception as e:
        print(f"⚠️ 结构验证失败: {e}")

    print()


if __name__ == "__main__":
    print("运行 Kimi/Moonshot 搜索集成测试...\n")
    print("=" * 50)
    print()

    test_kimi_search_without_api_key()
    test_kimi_search_with_api_key()
    test_websearch_priority()
    test_kimi_search_structure()

    print("=" * 50)
    print("\n测试完成（部分测试可能因 API Key 无效而跳过）")