#!/usr/bin/env python3
"""
Collector Agent
负责从多种来源采集新闻
"""

import asyncio
import hashlib
from typing import List, Dict, Any, Optional
from datetime import datetime
import yaml
from pathlib import Path
import sys

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from scripts.models import RawNewsItem


class CollectorAgent:
    """新闻采集Agent"""

    def __init__(self, config_path: str = None):
        self.config_path = config_path or "config/news_sources.yaml"
        self.sources = self._load_sources()
        self._seen_hashes = set()

    def _load_sources(self) -> List[Dict[str, Any]]:
        """加载新闻源配置"""
        config_file = Path(self.config_path)
        if not config_file.exists():
            print(f"配置文件不存在: {self.config_path}")
            return []

        with open(config_file, "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)
            return config.get("sources", [])

    def _generate_hash(self, url: str, title: str = "") -> str:
        """生成去重hash"""
        content = f"{url}:{title}"
        return hashlib.md5(content.encode()).hexdigest()

    async def fetch_all(self) -> List[Dict[str, Any]]:
        """并行采集所有配置的源"""
        if not self.sources:
            print("没有配置新闻源")
            return []

        # 过滤启用的源
        enabled_sources = [s for s in self.sources if s.get("enabled", True)]

        if not enabled_sources:
            print("没有启用的新闻源")
            return []

        print(f"开始采集，共 {len(enabled_sources)} 个新闻源...")

        # 创建采集任务
        tasks = [self._fetch_source(source) for source in enabled_sources]

        # 并行执行，带异常处理
        results = await asyncio.gather(*tasks, return_exceptions=True)

        all_items = []
        for i, result in enumerate(results):
            source_name = enabled_sources[i].get("name", f"源{i}")
            if isinstance(result, Exception):
                print(f"  [{source_name}] 采集失败: {result}")
                continue

            item_count = len(result) if result else 0
            print(f"  [{source_name}] 采集到 {item_count} 条")
            all_items.extend(result)

        # 去重
        deduplicated = self._deduplicate(all_items)
        print(f"采集完成，共 {len(all_items)} 条，去重后 {len(deduplicated)} 条")

        return deduplicated

    def _deduplicate(self, items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """去重"""
        seen_hashes = set()
        unique_items = []

        for item in items:
            item_hash = self._generate_hash(item.get("url", ""), item.get("title", ""))

            if item_hash not in seen_hashes:
                seen_hashes.add(item_hash)
                unique_items.append(item)

        return unique_items

    async def _fetch_source(self, source: Dict[str, Any]) -> List[Dict[str, Any]]:
        """采集单个源"""
        source_type = source.get("type", "")

        if source_type == "rss":
            return await self._fetch_rss(source)
        elif source_type == "search":
            return await self._fetch_search(source)
        elif source_type == "api":
            return await self._fetch_api(source)
        elif source_type == "custom":
            return await self._fetch_custom(source)
        else:
            print(f"未知源类型: {source_type}")
            return []

    async def _fetch_rss(self, source: Dict[str, Any]) -> List[Dict[str, Any]]:
        """采集RSS源"""
        from skills.fetch_rss.main import fetch_rss_feed

        url = source.get("url", "")
        max_items = source.get("max_items", 20)
        category = source.get("category", "")

        if not url:
            return []

        try:
            # 在线程池中执行同步IO
            loop = asyncio.get_event_loop()
            items = await loop.run_in_executor(
                None,
                fetch_rss_feed,
                url,
                max_items,
                category
            )

            # 添加分类信息
            for item in items:
                if not item.get("category"):
                    item["category"] = category

            return items

        except Exception as e:
            print(f"RSS采集异常: {e}")
            return []

    async def _fetch_search(self, source: Dict[str, Any]) -> List[Dict[str, Any]]:
        """从搜索引擎采集"""
        from skills.fetch_search.main import search_news

        keywords = source.get("keywords", [])
        max_results = source.get("max_results", 20)
        category = source.get("category", "")

        if not keywords:
            return []

        try:
            loop = asyncio.get_event_loop()
            items = await loop.run_in_executor(
                None,
                search_news,
                keywords,
                max_results,
                "duckduckgo"
            )

            for item in items:
                if not item.get("category"):
                    item["category"] = category

            return items

        except Exception as e:
            print(f"搜索引擎采集异常: {e}")
            return []

    async def _fetch_api(self, source: Dict[str, Any]) -> List[Dict[str, Any]]:
        """从新闻API采集"""
        # 目前简化处理，实际可扩展支持NewsAPI等
        print(f"API采集未实现: {source.get('name', '')}")
        return []

    async def _fetch_custom(self, source: Dict[str, Any]) -> List[Dict[str, Any]]:
        """从自定义源采集"""
        # 自定义网页采集
        from skills.fetch_webpage.main import fetch_webpage
        from skills.parse_html.main import extract_content

        url = source.get("url", "")
        if not url:
            return []

        try:
            loop = asyncio.get_event_loop()

            # 获取HTML
            html_data = await loop.run_in_executor(
                None,
                fetch_webpage,
                url
            )

            if html_data.get("status") != "success":
                return []

            # 解析内容
            content = await loop.run_in_executor(
                None,
                extract_content,
                url,
                html_data.get("html", "")
            )

            if not content.get("content"):
                return []

            return [{
                "title": content.get("title", ""),
                "url": url,
                "summary": content.get("summary", ""),
                "published": datetime.now(),
                "source": source.get("name", ""),
                "category": source.get("category", ""),
                "author": content.get("author", ""),
                "html": html_data.get("html", "")
            }]

        except Exception as e:
            print(f"自定义源采集异常: {e}")
            return []

    async def fetch_category(self, category: str) -> List[Dict[str, Any]]:
        """采集指定分类"""
        category_sources = [
            s for s in self.sources
            if s.get("category") == category and s.get("enabled", True)
        ]

        if not category_sources:
            print(f"没有找到分类为 {category} 的新闻源")
            return []

        print(f"采集分类 '{category}'，共 {len(category_sources)} 个源")

        tasks = [self._fetch_source(source) for source in category_sources]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        all_items = []
        for result in results:
            if isinstance(result, Exception):
                continue
            all_items.extend(result)

        deduplicated = self._deduplicate(all_items)
        return deduplicated

    def get_source_status(self) -> Dict[str, Any]:
        """获取新闻源状态"""
        return {
            "total": len(self.sources),
            "enabled": len([s for s in self.sources if s.get("enabled", True)]),
            "disabled": len([s for s in self.sources if not s.get("enabled", True)]),
            "by_type": {
                "rss": len([s for s in self.sources if s.get("type") == "rss"]),
                "search": len([s for s in self.sources if s.get("type") == "search"]),
                "api": len([s for s in self.sources if s.get("type") == "api"]),
                "custom": len([s for s in self.sources if s.get("type") == "custom"]),
            }
        }


async def main():
    """测试采集功能"""
    print("=" * 50)
    print("Collector Agent 测试")
    print("=" * 50)

    collector = CollectorAgent()

    # 显示源状态
    status = collector.get_source_status()
    print(f"\n新闻源状态: {status}")

    # 采集所有
    print("\n开始采集...")
    items = await collector.fetch_all()

    print(f"\n采集结果: 共 {len(items)} 条")

    # 显示前3条
    for i, item in enumerate(items[:3], 1):
        print(f"\n--- 新闻 {i} ---")
        print(f"标题: {item.get('title', '')[:50]}...")
        print(f"来源: {item.get('source', '')}")
        print(f"URL: {item.get('url', '')[:50]}...")


if __name__ == "__main__":
    asyncio.run(main())
