#!/usr/bin/env python3
"""
Collector Agent 单元测试
"""

import unittest
import asyncio
from unittest.mock import patch, MagicMock
from datetime import datetime
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.collector.collector import CollectorAgent


class TestCollectorAgent(unittest.TestCase):
    """Collector Agent测试类"""

    def setUp(self):
        """测试前准备"""
        self.agent = CollectorAgent()

    def test_generate_hash(self):
        """测试hash生成"""
        hash1 = self.agent._generate_hash("http://example.com", "Title")
        hash2 = self.agent._generate_hash("http://example.com", "Title")
        hash3 = self.agent._generate_hash("http://example.com", "Different")

        self.assertEqual(hash1, hash2)
        self.assertNotEqual(hash1, hash3)

    def test_generate_hash_empty(self):
        """测试空字符串hash"""
        hash_val = self.agent._generate_hash("", "")
        self.assertIsInstance(hash_val, str)
        self.assertEqual(len(hash_val), 32)  # MD5 hash length

    def test_load_sources_empty_config(self):
        """测试加载空配置"""
        agent = CollectorAgent(config_path="nonexistent.yaml")
        self.assertEqual(agent.sources, [])

    def test_load_sources_invalid_yaml(self):
        """测试加载无效YAML"""
        # 创建临时无效配置文件
        import tempfile
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write("invalid: yaml: content:")
            temp_path = f.name

        try:
            agent = CollectorAgent(config_path=temp_path)
            # 应该返回空列表而不是崩溃
            self.assertIsInstance(agent.sources, list)
        finally:
            Path(temp_path).unlink()

    def test_deduplicate(self):
        """测试去重功能"""
        items = [
            {"url": "http://example.com/1", "title": "Article 1"},
            {"url": "http://example.com/1", "title": "Article 1"},  # 重复
            {"url": "http://example.com/2", "title": "Article 2"},
        ]

        result = self.agent._deduplicate(items)

        self.assertEqual(len(result), 2)
        self.assertEqual(result[0]["url"], "http://example.com/1")
        self.assertEqual(result[1]["url"], "http://example.com/2")

    def test_get_source_status(self):
        """测试获取源状态"""
        status = self.agent.get_source_status()

        self.assertIn("total", status)
        self.assertIn("enabled", status)
        self.assertIn("disabled", status)
        self.assertIn("by_type", status)


class TestCollectorIntegration(unittest.TestCase):
    """Collector集成测试"""

    @classmethod
    def setUpClass(cls):
        """测试类初始化"""
        cls.agent = CollectorAgent()

    @unittest.skipIf(True, "需要网络连接")
    def test_fetch_all_with_network(self):
        """测试完整采集流程（需要网络）"""
        result = asyncio.run(self.agent.fetch_all())

        self.assertIsInstance(result, list)
        # 不检查具体数量，因为取决于配置的源

    @unittest.skipIf(True, "需要网络连接")
    def test_fetch_rss_live(self):
        """测试RSS实际采集"""
        result = asyncio.run(
            self.agent._fetch_rss({
                "url": "https://feeds.bbci.co.uk/news/rss.xml",
                "type": "rss"
            })
        )

        self.assertIsInstance(result, list)


class TestCollectorMocked(unittest.TestCase):
    """使用Mock的Collector测试"""

    def setUp(self):
        self.agent = CollectorAgent()

    @patch('agents.collector.collector.asyncio.gather')
    def test_fetch_all_empty_results(self, mock_gather):
        """测试空采集结果"""
        mock_gather.return_value = []

        result = asyncio.run(self.agent.fetch_all())

        self.assertEqual(result, [])

    @patch('agents.collector.collector.asyncio.gather')
    def test_fetch_all_with_results(self, mock_gather):
        """测试有结果的采集"""
        mock_gather.return_value = [
            [{"title": "Test 1", "url": "http://test.com/1"}],
            [{"title": "Test 2", "url": "http://test.com/2"}]
        ]

        result = asyncio.run(self.agent.fetch_all())

        self.assertEqual(len(result), 2)
        self.assertEqual(result[0]["title"], "Test 1")


if __name__ == "__main__":
    unittest.main()
