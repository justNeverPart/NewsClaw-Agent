#!/usr/bin/env python3
"""
Parser Agent
负责解析HTML内容，提取结构化数据
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
import uuid
from pathlib import Path
import yaml
import asyncio
import sys

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from scripts.models import ParsedNews


class ParserAgent:
    """内容解析Agent"""

    def __init__(self, config_path: str = None):
        self.config_path = config_path or "config/user_preferences.yaml"
        self.filter_rules = self._load_filter_rules()

    def _load_filter_rules(self) -> Dict[str, Any]:
        """加载解析过滤规则"""
        config_file = Path("config/user_preferences.yaml")
        if config_file.exists():
            with open(config_file, "r", encoding="utf-8") as f:
                config = yaml.safe_load(f)
                return config.get("filter_rules", {})
        return {}

    def parse_batch(self, raw_items: List[Dict[str, Any]]) -> List[ParsedNews]:
        """
        批量解析原始新闻条目

        Args:
            raw_items: 原始新闻条目列表

        Returns:
            ParsedNews对象列表
        """
        parsed_news = []

        for i, item in enumerate(raw_items):
            try:
                parsed = self._parse_item(item)
                if parsed:
                    parsed_news.append(parsed)

                # 进度显示
                if (i + 1) % 10 == 0:
                    print(f"  已解析 {i + 1}/{len(raw_items)} 条")

            except Exception as e:
                print(f"  解析第 {i + 1} 条失败: {e}")
                continue

        print(f"  解析完成: {len(parsed_news)}/{len(raw_items)} 条成功")
        return parsed_news

    def _parse_item(self, item: Dict[str, Any]) -> Optional[ParsedNews]:
        """解析单个新闻条目"""
        url = item.get("url", "")
        if not url:
            return None

        # 解析时间
        published = self._parse_datetime(item.get("published"))

        # 获取HTML内容进行解析
        content_data = self._extract_content(url, item.get("html", ""))

        if not content_data:
            # 如果没有提取到正文，使用RSS摘要
            content_data = {
                "content": item.get("summary", ""),
                "summary": item.get("summary", "")[:200],
                "author": item.get("author"),
                "images": []
            }

        # 检测语言
        content_text = content_data.get("content", "") or item.get("summary", "")
        language = self._detect_language(content_text)

        # 提取关键词
        keywords = self._extract_keywords(content_text, language)

        # 构建ParsedNews
        parsed = ParsedNews(
            id=str(uuid.uuid4()),
            title=item.get("title", "") or self._generate_title_from_url(url),
            content=content_data.get("content", ""),
            summary=content_data.get("summary", "")[:200] if content_data.get("summary") else "",
            source=item.get("source", "") or self._extract_domain(url),
            source_url=url,
            author=content_data.get("author") or item.get("author"),
            published_at=published,
            categories=[item.get("category", "")] if item.get("category") else [],
            images=content_data.get("images", []),
            language=language,
            keywords=keywords,
            quality_score=0.0,  # 质量分数由Filter Agent计算
            status="new",
            parse_timestamp=datetime.now()
        )

        return parsed

    def _extract_content(self, url: str, html: str = None) -> Dict[str, Any]:
        """提取网页内容"""
        from skills.parse_html.main import extract_content

        if html:
            # 直接解析提供的HTML
            return extract_content(url, html)
        else:
            # 获取网页内容
            return extract_content(url)

    def _parse_datetime(self, date_value) -> Optional[datetime]:
        """解析日期时间"""
        if not date_value:
            return None

        if isinstance(date_value, datetime):
            return date_value

        if isinstance(date_value, str):
            # 尝试ISO格式
            try:
                return datetime.fromisoformat(date_value.replace('Z', '+00:00'))
            except Exception:
                pass

            # 尝试其他常见格式
            formats = [
                "%Y-%m-%d %H:%M:%S",
                "%Y-%m-%dT%H:%M:%S",
                "%Y-%m-%d",
                "%d/%m/%Y",
                "%m/%d/%Y"
            ]

            for fmt in formats:
                try:
                    return datetime.strptime(date_value[:19], fmt)
                except Exception:
                    continue

        return None

    def _detect_language(self, text: str) -> str:
        """检测语言"""
        if not text:
            return "en"

        # 统计中文字符
        chinese_chars = sum(1 for c in text if '\u4e00' <= c <= '\u9fff')
        total_chars = len(text)

        if total_chars == 0:
            return "en"

        chinese_ratio = chinese_chars / total_chars
        return "zh" if chinese_ratio > 0.3 else "en"

    def _extract_keywords(self, text: str, language: str) -> List[str]:
        """提取关键词"""
        if not text:
            return []

        # 简单分词
        import re
        # 中英文混合分词
        words = re.findall(r'[\u4e00-\u9fff]+|[a-zA-Z]+', text)

        # 停用词
        stopwords = {
            'zh': {'的', '了', '是', '在', '我', '有', '和', '就', '不', '人', '都', '一', '一个', '上', '也', '很', '到', '说', '要', '去', '你', '会', '着', '没有', '看', '好', '自己', '这', '那', '个', '们', '与', '为', '而', '于', '对', '等', '或', '但', '如果', '因为', '所以', '可以', '这个', '那个', '什么', '怎么', '如何'},
            'en': {'the', 'a', 'an', 'is', 'are', 'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should', 'may', 'might', 'must', 'shall', 'can', 'need', 'to', 'of', 'in', 'for', 'on', 'with', 'at', 'by', 'from', 'as', 'into', 'through', 'during', 'before', 'after', 'above', 'below', 'between', 'under', 'again', 'further', 'then', 'once', 'here', 'there', 'when', 'where', 'why', 'how', 'all', 'each', 'few', 'more', 'most', 'other', 'some', 'such', 'no', 'nor', 'not', 'only', 'own', 'same', 'so', 'than', 'too', 'very', 'just', 'and', 'but', 'if', 'or', 'because', 'as', 'until', 'while', 'although', 'this', 'that', 'these', 'those'}
        }

        # 统计词频
        word_freq = {}
        for word in words:
            word_lower = word.lower()
            # 过滤停用词和短词
            if word_lower not in stopwords.get(language, set()) and len(word) >= 2:
                word_freq[word_lower] = word_freq.get(word_lower, 0) + 1

        # 取频率最高的5个词
        sorted_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
        return [w[0] for w in sorted_words[:5]]

    def _generate_title_from_url(self, url: str) -> str:
        """从URL生成标题"""
        from urllib.parse import urlparse
        try:
            parsed = urlparse(url)
            path = parsed.path.strip('/')
            if path:
                # 取路径最后一段
                title = path.split('/')[-1]
                # 去除文件扩展名
                title = title.rsplit('.', 1)[0] if '.' in title else title
                # 替换下划线和连字符
                title = title.replace('-', ' ').replace('_', ' ')
                return title[:50]
        except Exception:
            pass
        return "未命名文章"

    def _extract_domain(self, url: str) -> str:
        """从URL提取域名"""
        from urllib.parse import urlparse
        try:
            parsed = urlparse(url)
            domain = parsed.netloc
            # 去除www前缀
            if domain.startswith('www.'):
                domain = domain[4:]
            return domain
        except Exception:
            return ""


async def main():
    """测试解析功能"""
    print("=" * 50)
    print("Parser Agent 测试")
    print("=" * 50)

    parser = ParserAgent()

    # 模拟原始数据
    test_items = [
        {
            "title": "测试新闻标题",
            "url": "https://example.com/test-article",
            "summary": "这是一条测试新闻的摘要内容。",
            "source": "测试源",
            "category": "测试",
            "published": datetime.now().isoformat()
        }
    ]

    # 解析
    print("\n开始解析...")
    results = parser.parse_batch(test_items)

    print(f"\n解析结果: {len(results)} 条")

    for news in results:
        print(f"\n--- ParsedNews ---")
        print(f"ID: {news.id}")
        print(f"标题: {news.title}")
        print(f"来源: {news.source}")
        print(f"语言: {news.language}")
        print(f"关键词: {news.keywords}")


if __name__ == "__main__":
    asyncio.run(main())
