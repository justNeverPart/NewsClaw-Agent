#!/usr/bin/env python3
"""
fetch_rss Skill
从RSS订阅源获取新闻
"""

import feedparser
from typing import List, Dict, Any, Optional
from datetime import datetime
import argparse
import json


def fetch_rss_feed(url: str, max_items: int = 20, category: str = "") -> List[Dict[str, Any]]:
    """
    抓取RSS订阅源

    Args:
        url: RSS订阅源URL
        max_items: 最大条目数
        category: 分类标签

    Returns:
        新闻条目列表
    """
    try:
        feed = feedparser.parse(url)

        items = []
        for entry in feed.entries[:max_items]:
            # 提取内容摘要
            summary = _extract_summary(entry)

            # 解析发布时间
            published = _parse_date(entry.get("published"))

            item = {
                "title": entry.get("title", ""),
                "url": entry.get("link", ""),
                "summary": summary,
                "published": published,
                "source": feed.feed.get("title", ""),
                "category": category,
                "author": entry.get("author", ""),
                "html": ""  # RSS不直接提供HTML内容
            }
            items.append(item)

        return items

    except Exception as e:
        print(f"RSS fetch error: {e}")
        return []


def _extract_summary(entry) -> str:
    """从RSS条目中提取摘要"""
    # 优先使用summary_detail
    if hasattr(entry, 'summary_detail') and entry.summary_detail:
        return entry.summary_detail.get('value', '')

    # 次选summary
    if hasattr(entry, 'summary') and entry.summary:
        return entry.summary

    # 尝试content
    if hasattr(entry, 'content') and entry.content:
        return entry.content[0].get('value', '')

    return ''


def _parse_date(date_str: Optional[str]) -> Optional[datetime]:
    """解析日期字符串为datetime对象"""
    if not date_str:
        return None

    try:
        from email.utils import parsedate_to_datetime
        return parsedate_to_datetime(date_str)
    except Exception:
        pass

    try:
        # 尝试ISO格式
        return datetime.fromisoformat(date_str.replace('Z', '+00:00'))
    except Exception:
        pass

    try:
        # 尝试常见格式
        from email.utils import parsedate
        parsed = parsedate(date_str)
        if parsed:
            return datetime(*parsed[:6])
    except Exception:
        pass

    return None


def main():
    """命令行入口"""
    parser = argparse.ArgumentParser(description='从RSS源获取新闻')
    parser.add_argument("--url", required=True, help="RSS订阅源URL")
    parser.add_argument("--max_items", type=int, default=20, help="最大条目数")
    parser.add_argument("--category", default="", help="分类标签")

    args = parser.parse_args()

    items = fetch_rss_feed(args.url, args.max_items, args.category)

    # 输出JSON结果
    print(json.dumps(items, ensure_ascii=False, indent=2, default=_json_serializer))


def _json_serializer(obj):
    """JSON序列化辅助函数"""
    if isinstance(obj, datetime):
        return obj.isoformat()
    raise TypeError(f"Object of type {type(obj)} is not JSON serializable")


if __name__ == "__main__":
    main()
