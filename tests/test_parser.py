#!/usr/bin/env python3
"""
Parser Agent 单元测试
"""

import unittest
from datetime import datetime
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.parser.parser import ParserAgent
from scripts.models import ParsedNews


class TestParserAgent(unittest.TestCase):
    """Parser Agent测试类"""

    def setUp(self):
        self.agent = ParserAgent()

    def test_detect_language_chinese(self):
        """测试中文检测"""
        text = "这是一段中文文本，用于测试语言检测功能。"
        lang = self.agent._detect_language(text)
        self.assertEqual(lang, "zh")

    def test_detect_language_english(self):
        """测试英文检测"""
        text = "This is an English text for testing language detection."
        lang = self.agent._detect_language(text)
        self.assertEqual(lang, "en")

    def test_detect_language_mixed(self):
        """测试中英混合"""
        text = "这是一个English混合的text文本"
        lang = self.agent._detect_language(text)
        self.assertEqual(lang, "zh")

    def test_detect_language_empty(self):
        """测试空文本"""
        lang = self.agent._detect_language("")
        self.assertEqual(lang, "en")

    def test_extract_keywords(self):
        """测试关键词提取"""
        text = "人工智能 机器学习 深度学习 是 重要 的 技术 发展"
        keywords = self.agent._extract_keywords(text, "zh")
        self.assertIsInstance(keywords, list)
        self.assertLessEqual(len(keywords), 5)

    def test_extract_keywords_english(self):
        """测试英文关键词提取"""
        text = "Machine learning is an important technology for AI development"
        keywords = self.agent._extract_keywords(text, "en")
        self.assertIsInstance(keywords, list)

    def test_extract_keywords_empty(self):
        """测试空内容关键词提取"""
        keywords = self.agent._extract_keywords("", "zh")
        self.assertEqual(keywords, [])

    def test_parse_batch_empty(self):
        """测试批量解析空列表"""
        result = self.agent.parse_batch([])
        self.assertEqual(result, [])

    def test_parse_item_missing_url(self):
        """测试解析缺少URL的条目"""
        item = {"title": "Test", "content": "Content"}
        result = self.agent._parse_item(item)
        self.assertIsNone(result)

    def test_generate_title_from_url(self):
        """测试从URL生成标题"""
        url = "https://example.com/articles/how-to-learn-python"
        title = self.agent._generate_title_from_url(url)
        self.assertIn("python", title.lower())

    def test_generate_title_from_url_simple(self):
        """测试简单URL标题生成"""
        url = "https://example.com/article"
        title = self.agent._generate_title_from_url(url)
        self.assertIsInstance(title, str)
        self.assertTrue(len(title) > 0)

    def test_extract_domain(self):
        """测试域名提取"""
        url = "https://www.example.com/articles/test"
        domain = self.agent._extract_domain(url)
        self.assertEqual(domain, "example.com")

    def test_extract_domain_with_www(self):
        """测试带www的域名提取"""
        url = "https://www.techcrunch.com/article"
        domain = self.agent._extract_domain(url)
        self.assertEqual(domain, "techcrunch.com")


class TestParsedNewsModel(unittest.TestCase):
    """ParsedNews模型测试"""

    def test_create_parsed_news(self):
        """测试创建ParsedNews"""
        news = ParsedNews(
            title="Test Title",
            content="Test content",
            source="Test Source"
        )

        self.assertEqual(news.title, "Test Title")
        self.assertEqual(news.content, "Test content")
        self.assertEqual(news.source, "Test Source")
        self.assertIsNotNone(news.id)
        self.assertIsNotNone(news.parse_timestamp)

    def test_to_db_dict(self):
        """测试转换为数据库字典"""
        news = ParsedNews(
            title="Test",
            content="Content",
            categories=["AI", "Tech"],
            keywords=["AI", "test"]
        )

        db_dict = news.to_db_dict()

        self.assertIsInstance(db_dict, dict)
        self.assertEqual(db_dict["title"], "Test")
        self.assertEqual(db_dict["content"], "Content")
        self.assertIn("AI", db_dict["categories"])

    def test_from_db_dict(self):
        """测试从数据库字典创建"""
        db_dict = {
            "id": "test-id",
            "title": "Test Title",
            "content": "Test content",
            "summary": "Summary",
            "source": "Source",
            "source_url": "http://test.com",
            "author": None,
            "published_at": "2024-01-01T12:00:00",
            "categories": '["AI"]',
            "images": "[]",
            "language": "zh",
            "keywords": '["test"]',
            "quality_score": 0.8,
            "status": "new"
        }

        news = ParsedNews.from_db_dict(db_dict)

        self.assertEqual(news.title, "Test Title")
        self.assertEqual(news.language, "zh")
        self.assertEqual(news.categories, ["AI"])


if __name__ == "__main__":
    unittest.main()
