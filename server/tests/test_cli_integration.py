#!/usr/bin/env python3
"""CLI Integration Test - Verify enhancement triggers"""

import sys
import json
import requests

BASE_URL = "http://localhost:8000"

def stream_query(query: str):
    """Stream query and return final result"""
    url = f"{BASE_URL}/api/v1/agent/stream"
    params = {"agent_name": "cli", "input": query}

    result = ""
    with requests.get(url, params=params, stream=True, timeout=120) as resp:
        for line in resp.iter_lines(decode_unicode=True):
            if line and line.startswith("data: "):
                try:
                    data = json.loads(line[6:])
                    if data.get("type") == "done":
                        result = data.get("result", "")
                        break
                except json.JSONDecodeError:
                    continue
    return result

def test_trend_query():
    """Test 1: Trend query should trigger trend insight"""
    print("\n=== Test 1: Trend Query ===")
    query = "2026年AI技术趋势"
    result = stream_query(query)

    # Check for trend insight markers
    markers = ["趋势洞察", "趋势判断", "增长率", "📊"]
    found = [m for m in markers if m in result]

    if found:
        print(f"[PASS] Found trend markers: {found}")
    else:
        print(f"[FAIL] No trend insight markers found")

    print(f"Result preview: {result[:300]}...")
    return len(found) > 0

def test_expert_view():
    """Test 2: Architecture query should trigger expert view"""
    print("\n=== Test 2: Expert View ===")
    query = "如何设计系统架构"
    result = stream_query(query)

    # Check for expert view markers
    markers = ["关键问题", "专家视角", "架构师", "🎯"]
    found = [m for m in markers if m in result]

    if found:
        print(f"[PASS] Found expert markers: {found}")
    else:
        print(f"[FAIL] No expert view markers found")

    print(f"Result preview: {result[:300]}...")
    return len(found) > 0

def test_emotion_detection():
    """Test 3: Anxiety query should trigger empathy"""
    print("\n=== Test 3: Emotion Detection ===")
    query = "我很焦虑这个问题怎么解决"
    result = stream_query(query)

    # Check for empathy markers
    markers = ["理解您的担心", "别担心", "我理解您的感受", "安心"]
    found = [m for m in markers if m in result]

    if found:
        print(f"[PASS] Found empathy markers: {found}")
    else:
        print(f"[FAIL] No empathy markers found")

    print(f"Result preview: {result[:300]}...")
    return len(found) > 0

if __name__ == "__main__":
    print("CLI Integration Test - Enhancement Triggers")
    print("=" * 50)

    results = []
    results.append(("Trend Query", test_trend_query()))
    results.append(("Expert View", test_expert_view()))
    results.append(("Emotion Detection", test_emotion_detection()))

    print("\n" + "=" * 50)
    print("Summary:")
    for name, passed in results:
        status = "PASS" if passed else "FAIL"
        print(f"  {name}: {status}")

    all_passed = all(r[1] for r in results)
    print(f"\nOverall: {'ALL PASSED' if all_passed else 'SOME FAILED'}")
    sys.exit(0 if all_passed else 1)