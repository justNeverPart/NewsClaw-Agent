#!/usr/bin/env python3
"""
fetch_search Skill
从搜索引擎获取新闻
"""

import requests
from bs4 import BeautifulSoup
from typing import List, Dict, Any, Optional
from datetime import datetime
import argparse
import json
import time


DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
}


def search_news(keywords: List[str], max_results: int = 20, engine: str = "duckduckgo") -> List[Dict[str, Any]]:
    """
    从搜索引擎搜索新闻

    Args:
        keywords: 搜索关键词列表
        max_results: 最大结果数
        engine: 搜索引擎（目前支持duckduckgo）

    Returns:
        新闻条目列表
    """
    if engine == "duckduckgo":
        return _search_duckduckgo(keywords, max_results)
    else:
        print(f"Unsupported engine: {engine}")
        return []


def _search_duckduckgo(keywords: List[str], max_results: int) -> List[Dict[str, Any]]:
    """从DuckDuckGo搜索"""
    query = " ".join(keywords)
    # DuckDuckGo新闻搜索URL
    url = f"https://duckduckgo.com/html/?q={query}+news&ia=news"

    try:
        session = requests.Session()
        response = session.get(url, headers=DEFAULT_HEADERS, timeout=15)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        items = []

        # DuckDuckGo结果结构
        for result in soup.select(".result")[:max_results]:
            try:
                # 标题和链接
                title_elem = result.select_one(".result__title a")
                if not title_elem:
                    continue

                title = title_elem.get_text(strip=True)
                link = title_elem.get("href", "")

                # 摘要
                snippet_elem = result.select_one(".result__snippet")
                snippet = snippet_elem.get_text(strip=True) if snippet_elem else ""

                # 来源和时间
                source_elem = result.select_one(".result__source")
                source = source_elem.get_text(strip=True).replace("-", "").strip() if source_elem else ""

                # 时间
                time_elem = result.select_one(".result__time")
                published = _parse_relative_time(time_elem.get_text(strip=True) if time_elem else "") or datetime.now()

                items.append({
                    "title": title,
                    "url": link,
                    "summary": snippet,
                    "source": source,
                    "published": published,
                    "category": "",
                    "author": ""
                })

            except Exception as e:
                continue

        return items

    except Exception as e:
        print(f"Search error: {e}")
        return []


def _parse_relative_time(time_str: str) -> Optional[datetime]:
    """解析相对时间"""
    if not time_str:
        return None

    now = datetime.now()

    try:
        # 常见格式: "2 hours ago", "yesterday", "3 days ago"
        time_str = time_str.lower().strip()

        if "hour" in time_str:
            import re
            match = re.search(r'(\d+)', time_str)
            if match:
                hours = int(match.group(1))
                return now.replace(minute=0, second=0, microsecond=0)
        elif "day" in time_str:
            import re
            match = re.search(r'(\d+)', time_str)
            if match:
                days = int(match.group(1))
                from datetime import timedelta
                return now - timedelta(days=days)
        elif "yesterday" in time_str:
            from datetime import timedelta
            return now - timedelta(days=1)
        elif "week" in time_str:
            from datetime import timedelta
            return now - timedelta(days=7)

    except Exception:
        pass

    return now


def main():
    """命令行入口"""
    parser = argparse.ArgumentParser(description='从搜索引擎获取新闻')
    parser.add_argument("--keywords", required=True, help="搜索关键词（多个用空格分隔）")
    parser.add_argument("--max_results", type=int, default=20, help="最大结果数")
    parser.add_argument("--engine", default="duckduckgo", help="搜索引擎")

    args = parser.parse_args()

    keywords = args.keywords.split()
    items = search_news(keywords, args.max_results, args.engine)

    print(json.dumps(items, ensure_ascii=False, indent=2, default=_json_serializer))


def _json_serializer(obj):
    """JSON序列化辅助函数"""
    if isinstance(obj, datetime):
        return obj.isoformat()
    raise TypeError(f"Object of type {type(obj)} is not JSON serializable")


if __name__ == "__main__":
    main()
