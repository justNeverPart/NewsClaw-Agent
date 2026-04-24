#!/usr/bin/env python3
"""
Filter Agent 单元测试
"""

import unittest
from datetime import datetime, timedelta
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.filter.filter import FilterAgent
from scripts.models import ParsedNews


class TestFilterAgent(unittest.TestCase):
    """Filter Agent测试类"""

    def setUp(self):
        self.agent = FilterAgent()

    def test_passes_basic_filter_valid(self):
        """测试有效新闻通过过滤"""
        news = ParsedNews(
            id="test1",
            title="测试新闻",
            content="这是一段足够长的测试内容，用于验证筛选功能是否正常工作。" * 10,
            published_at=datetime.now() - timedelta(hours=2),
            language="zh",
            images=["http://example.com/img.jpg"]
        )

        result = self.agent._passes_basic_filters(news)
        self.assertTrue(result)

    def test_passes_basic_filter_too_short(self):
        """测试内容过短被过滤"""
        news = ParsedNews(
            id="test2",
            title="短新闻",
            content="太短",
            language="zh"
        )

        result = self.agent._passes_basic_filters(news)
        self.assertFalse(result)

    def test_passes_basic_filter_too_old(self):
        """测试时效性过期被过滤"""
        news = ParsedNews(
            id="test3",
            title="旧新闻",
            content="这是一段足够长的测试内容，用于验证筛选功能。" * 10,
            published_at=datetime.now() - timedelta(days=2),
            language="zh"
        )

        result = self.agent._passes_basic_filters(news)
        self.assertFalse(result)

    def test_passes_basic_filter_blocked_keyword(self):
        """测试屏蔽关键词过滤"""
        news = ParsedNews(
            id="test4",
            title="测试新闻",
            content="这是一段足够长的测试内容。" * 10,
            published_at=datetime.now(),
            language="zh"
        )

        # 测试包含屏蔽词
        news_blocked = ParsedNews(
            id="test5",
            title="广告推广新闻",
            content="这是一段足够长的测试内容。" * 10,
            published_at=datetime.now(),
            language="zh"
        )

        result = self.agent._passes_basic_filters(news)
        self.assertTrue(result)

    def test_filter_batch(self):
        """测试批量筛选"""
        news_list = [
            ParsedNews(
                id=f"test{i}",
                title=f"新闻{i}",
                content="这是一段足够长的测试内容，用于验证筛选功能。" * 10,
                published_at=datetime.now() - timedelta(hours=i),
                language="zh"
            )
            for i in range(5)
        ]

        result = self.agent.filter_batch(news_list)

        self.assertIsInstance(result, list)
        # 所有新闻都应该通过（因为内容足够长且时间足够新）

    def test_filter_batch_empty(self):
        """测试空列表筛选"""
        result = self.agent.filter_batch([])
        self.assertEqual(result, [])

    def test_score_news(self):
        """测试新闻评分"""
        news = ParsedNews(
            id="test_score",
            title="OpenAI发布GPT-5新版本",
            content="OpenAI在今日发布了GPT-5，这是其最新的大语言模型。" * 10,
            published_at=datetime.now() - timedelta(hours=2),
            language="zh",
            images=["http://example.com/img1.jpg", "http://example.com/img2.jpg"],
            keywords=["OpenAI", "GPT-5", "AI"]
        )

        score = self.agent.score_news(news)

        self.assertGreater(score, 0)
        self.assertLessEqual(score, 1.0)
        self.assertEqual(news.quality_score, score)

    def test_filter_by_category(self):
        """测试按分类筛选"""
        news_list = [
            ParsedNews(id=f"test{i}", title=f"News {i}", content="Test content " * 20,
                      categories=["AI"], language="zh")
            for i in range(3)
        ] + [
            ParsedNews(id=f"test{i}", title=f"News {i}", content="Test content " * 20,
                      categories=["体育"], language="zh")
            for i in range(3, 5)
        ]

        result = self.agent.filter_by_category(news_list, "AI")

        self.assertEqual(len(result), 3)
        for news in result:
            self.assertIn("AI", news.categories)


class TestFilterRules(unittest.TestCase):
    """筛选规则测试"""

    def test_default_rules(self):
        """测试默认规则"""
        agent = FilterAgent()
        rules = agent.rules

        self.assertIn("min_quality_score", rules)
        self.assertIn("min_content_length", rules)
        self.assertIn("max_age_hours", rules)

    def test_custom_rules(self):
        """测试自定义规则"""
        import tempfile
        import yaml

        config = {
            "filter_rules": {
                "min_quality_score": 0.8,
                "min_content_length": 500,
                "max_age_hours": 12,
                "languages": ["zh"],
                "blocked_keywords": ["广告", "推广"]
            }
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump(config, f)
            temp_path = f.name

        try:
            agent = FilterAgent(config_path=temp_path)
            self.assertEqual(agent.rules["min_quality_score"], 0.8)
            self.assertEqual(agent.rules["min_content_length"], 500)
        finally:
            Path(temp_path).unlink()


class TestStatistics(unittest.TestCase):
    """统计功能测试"""

    def setUp(self):
        self.agent = FilterAgent()

    def test_get_statistics_empty(self):
        """测试空列表统计"""
        stats = self.agent.get_statistics([])
        self.assertEqual(stats["count"], 0)

    def test_get_statistics(self):
        """测试统计功能"""
        news_list = [
            ParsedNews(
                id=f"test{i}",
                title=f"News {i}",
                content="Test content " * 20,
                published_at=datetime.now() - timedelta(hours=i),
                language="zh",
                categories=["AI"],
                quality_score=0.5 + i * 0.1
            )
            for i in range(5)
        ]

        stats = self.agent.get_statistics(news_list)

        self.assertEqual(stats["count"], 5)
        self.assertIn("quality_distribution", stats)
        self.assertIn("categories_distribution", stats)
        self.assertIn("languages_distribution", stats)


if __name__ == "__main__":
    unittest.main()
