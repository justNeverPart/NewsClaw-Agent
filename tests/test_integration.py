#!/usr/bin/env python3
"""
集成测试
测试完整的工作流程
"""

import unittest
import asyncio
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.master.master import MasterAgent


class TestIntegration(unittest.TestCase):
    """集成测试类"""

    def setUp(self):
        self.agent = MasterAgent()

    def test_help_command(self):
        """测试帮助命令"""
        result = asyncio.run(
            self.agent.handle_message("test_user", "帮助")
        )
        self.assertIn("新闻推送系统", result)
        self.assertIn("帮助", result)

    def test_help_command_english(self):
        """测试英文帮助命令"""
        result = asyncio.run(
            self.agent.handle_message("test_user", "help")
        )
        self.assertIn("新闻", result)

    def test_cancel_command(self):
        """测试取消命令"""
        result = asyncio.run(
            self.agent.handle_message("test_user", "取消推送")
        )
        self.assertIn("关闭", result)

    def test_cancel_command_short(self):
        """测试简短取消命令"""
        result = asyncio.run(
            self.agent.handle_message("test_user", "取消")
        )
        self.assertIn("关闭", result)

    def test_resume_command(self):
        """测试恢复命令"""
        result = asyncio.run(
            self.agent.handle_message("test_user", "恢复推送")
        )
        self.assertIn("恢复", result)

    def test_set_preferences_command(self):
        """测试设置偏好命令"""
        result = asyncio.run(
            self.agent.handle_message("test_user", "设置偏好 AI,体育,科技")
        )
        self.assertIn("AI", result)

    def test_unknown_command(self):
        """测试未知命令"""
        result = asyncio.run(
            self.agent.handle_message("test_user", "random text")
        )
        self.assertIn("未知", result)

    def test_news_command_basic(self):
        """测试基础新闻命令"""
        # 由于需要网络，这里只测试命令解析
        is_news = self.agent._is_news_command("新闻")
        self.assertTrue(is_news)

    def test_news_command_with_category(self):
        """测试带分类的新闻命令"""
        is_news = self.agent._is_news_command("新闻 AI")
        self.assertTrue(is_news)


class TestMasterAgentHelpers(unittest.TestCase):
    """Master Agent辅助方法测试"""

    def setUp(self):
        self.agent = MasterAgent()

    def test_is_help_command(self):
        """测试帮助命令识别"""
        self.assertTrue(self.agent._is_help_command("帮助"))
        self.assertTrue(self.agent._is_help_command("help"))
        self.assertTrue(self.agent._is_help_command("？"))
        self.assertFalse(self.agent._is_help_command("新闻"))

    def test_is_news_command(self):
        """测试新闻命令识别"""
        self.assertTrue(self.agent._is_news_command("新闻"))
        self.assertTrue(self.agent._is_news_command("新闻 AI"))
        self.assertTrue(self.agent._is_news_command("新闻体育"))
        self.assertFalse(self.agent._is_news_command("帮助"))

    def test_is_cancel_command(self):
        """测试取消命令识别"""
        self.assertTrue(self.agent._is_cancel_command("取消"))
        self.assertTrue(self.agent._is_cancel_command("取消推送"))
        self.assertTrue(self.agent._is_cancel_command("stop"))
        self.assertFalse(self.agent._is_cancel_command("恢复"))

    def test_is_resume_command(self):
        """测试恢复命令识别"""
        self.assertTrue(self.agent._is_resume_command("恢复"))
        self.assertTrue(self.agent._is_resume_command("恢复推送"))
        self.assertTrue(self.agent._is_resume_command("start"))
        self.assertFalse(self.agent._is_resume_command("取消"))

    def test_is_prefs_command(self):
        """测试偏好命令识别"""
        self.assertTrue(self.agent._is_prefs_command("设置偏好 AI"))
        self.assertTrue(self.agent._is_prefs_command("偏好设置"))
        self.assertFalse(self.agent._is_prefs_command("新闻"))

    def test_extract_interests(self):
        """测试兴趣提取"""
        result = self.agent._extract_interests("设置偏好 AI,体育,科技")
        self.assertEqual(result, "AI,体育,科技")

        result = self.agent._extract_interests("偏好设置 体育")
        self.assertEqual(result, "体育")

        result = self.agent._extract_interests("新闻")
        self.assertEqual(result, "")


class TestSkillsImport(unittest.TestCase):
    """Skill导入测试"""

    def test_fetch_rss_import(self):
        """测试fetch_rss导入"""
        try:
            from skills.fetch_rss.main import fetch_rss_feed
            self.assertTrue(callable(fetch_rss_feed))
        except ImportError as e:
            self.fail(f"Failed to import fetch_rss: {e}")

    def test_parse_html_import(self):
        """测试parse_html导入"""
        try:
            from skills.parse_html.main import extract_content
            self.assertTrue(callable(extract_content))
        except ImportError as e:
            self.fail(f"Failed to import parse_html: {e}")

    def test_score_quality_import(self):
        """测试score_quality导入"""
        try:
            from skills.score_quality.main import calculate_quality_score
            self.assertTrue(callable(calculate_quality_score))
        except ImportError as e:
            self.fail(f"Failed to import score_quality: {e}")

    def test_generate_summary_import(self):
        """测试generate_summary导入"""
        try:
            from skills.generate_summary.main import generate_all_summaries
            self.assertTrue(callable(generate_all_summaries))
        except ImportError as e:
            self.fail(f"Failed to import generate_summary: {e}")

    def test_push_qq_import(self):
        """测试push_qq导入"""
        try:
            from skills.push_qq.main import send_qq_message
            self.assertTrue(callable(send_qq_message))
        except ImportError as e:
            self.fail(f"Failed to import push_qq: {e}")


if __name__ == "__main__":
    unittest.main()
