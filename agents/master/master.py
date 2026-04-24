#!/usr/bin/env python3
"""
Master Agent
系统协调和用户交互入口
"""

from typing import Dict, Any, Optional
import asyncio
import re
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent))


class MasterAgent:
    """系统协调Agent"""

    def __init__(self):
        # 延迟导入，避免循环依赖
        self._collector = None
        self._parser = None
        self._filter = None
        self._summarizer = None
        self._distributor = None

    @property
    def collector(self):
        """延迟加载Collector Agent"""
        if self._collector is None:
            from agents.collector.collector import CollectorAgent
            self._collector = CollectorAgent()
        return self._collector

    @property
    def parser(self):
        """延迟加载Parser Agent"""
        if self._parser is None:
            from agents.parser.parser import ParserAgent
            self._parser = ParserAgent()
        return self._parser

    @property
    def filter(self):
        """延迟加载Filter Agent"""
        if self._filter is None:
            from agents.filter.filter import FilterAgent
            self._filter = FilterAgent()
        return self._filter

    @property
    def summarizer(self):
        """延迟加载Summarizer Agent"""
        if self._summarizer is None:
            from agents.summarizer.summarizer import SummarizerAgent
            self._summarizer = SummarizerAgent()
        return self._summarizer

    @property
    def distributor(self):
        """延迟加载Distributor Agent"""
        if self._distributor is None:
            from agents.distributor.distributor import DistributorAgent
            self._distributor = DistributorAgent()
        return self._distributor

    async def handle_message(self, user_id: str, message: str) -> str:
        """
        处理用户消息

        Args:
            user_id: 用户ID
            message: 用户消息

        Returns:
            响应文本
        """
        message = message.strip()

        # 帮助命令
        if self._is_help_command(message):
            return self._get_help_text()

        # 新闻命令
        if self._is_news_command(message):
            return await self._handle_news_request(user_id, message)

        # 取消推送
        if self._is_cancel_command(message):
            return self.distributor.handle_feedback(user_id, "取消")

        # 恢复推送
        if self._is_resume_command(message):
            return self.distributor.handle_feedback(user_id, "恢复")

        # 设置偏好
        if self._is_prefs_command(message):
            interests = self._extract_interests(message)
            return self.distributor.handle_feedback(user_id, f"设置偏好{interests}")

        # 详情命令
        if message.startswith("详情"):
            return self.distributor.handle_feedback(user_id, message)

        # 未知命令
        return self._get_default_response()

    def _is_help_command(self, message: str) -> bool:
        """检查是否为帮助命令"""
        return message in ["帮助", "help", "？", "?"]

    def _is_news_command(self, message: str) -> bool:
        """检查是否为新闻命令"""
        return message.startswith("新闻") or message == "新闻"

    def _is_cancel_command(self, message: str) -> bool:
        """检查是否为取消命令"""
        return message in ["取消推送", "取消", "stop"]

    def _is_resume_command(self, message: str) -> bool:
        """检查是否为恢复命令"""
        return message in ["恢复推送", "恢复", "resume", "start"]

    def _is_prefs_command(self, message: str) -> bool:
        """检查是否为偏好设置命令"""
        return message.startswith("设置偏好") or message.startswith("偏好设置")

    def _extract_interests(self, message: str) -> str:
        """提取兴趣标签"""
        # 匹配"设置偏好"或"偏好设置"后的内容
        match = re.search(r'(?:设置偏好|偏好设置)\s*(.*)', message)
        if match:
            return match.group(1).strip()
        return ""

    async def _handle_news_request(self, user_id: str, message: str) -> str:
        """处理新闻请求"""
        print(f"\n[Master] 处理新闻请求: {message}")

        # 提取分类
        category = None
        if len(message) > 2:
            category = message[2:].strip()

        try:
            # 1. 采集
            if category:
                print(f"  [1/4] 采集分类 '{category}' 的新闻...")
                raw_items = await self.collector.fetch_category(category)
            else:
                print(f"  [1/4] 采集所有新闻源...")
                raw_items = await self.collector.fetch_all()

            if not raw_items:
                return "抱歉，暂无相关新闻。您可以稍后再试，或尝试其他分类。"

            print(f"  [2/4] 解析 {len(raw_items)} 条新闻...")
            parsed_news = self.parser.parse_batch(raw_items[:20])  # 限制数量

            if not parsed_news:
                return "新闻内容解析失败，请稍后再试。"

            print(f"  [3/4] 筛选高质量新闻...")
            filtered_news = self.filter.filter_batch(parsed_news)

            if not filtered_news:
                return "抱歉，没有找到符合质量标准的新闻。"

            print(f"  [4/4] 生成摘要...")
            summaries = self.summarizer.summarize_batch(filtered_news[:5])

            # 构建响应
            return self._build_news_response(filtered_news, summaries, category)

        except Exception as e:
            print(f"  [Error] 新闻请求处理异常: {e}")
            return f"处理请求时出现错误: {str(e)}"

    def _build_news_response(
        self,
        news_list: list,
        summaries: list,
        category: str = None
    ) -> str:
        """构建新闻响应"""
        if not news_list:
            return "暂无相关新闻"

        header = "今日热点新闻" if not category else f"{category}领域热点"

        response = f"📰 {header}：\n\n"

        for i, (news, summary) in enumerate(zip(news_list, summaries), 1):
            cat = news.categories[0] if news.categories else "综合"
            news_id = news.id[-6:] if len(news.id) >= 6 else news.id

            response += f"{i}. [{cat}] {summary.title_summary}\n"
            response += f"   {summary.brief_summary}\n"
            response += f"   📎 详情{news_id}\n\n"

        response += "\n💡 回复「详情+序号」如「详情" + news_list[0].id[-6:] + "」查看详情"

        return response

    def _get_help_text(self) -> str:
        """获取帮助文本"""
        return """📰 新闻推送系统使用指南

【获取新闻】
• 新闻 - 获取最新精选摘要
• 新闻 [分类] - 获取指定分类，如「新闻 AI」

【查看详情】
• 详情[ID] - 查看新闻完整摘要

【推送管理】
• 取消推送 - 暂停推送
• 恢复推送 - 恢复推送

【个性化设置】
• 设置偏好 - 查看当前关注领域
• 设置偏好 [标签] - 更新关注领域，如「设置偏好 AI,体育,科技」

【其他】
• 帮助 - 显示本指南"""

    def _get_default_response(self) -> str:
        """获取默认响应"""
        return """未知命令。

发送「新闻」获取最新精选新闻
发送「帮助」查看使用指南"""


async def main():
    """测试Master Agent"""
    print("=" * 50)
    print("Master Agent 测试")
    print("=" * 50)

    agent = MasterAgent()

    # 测试帮助
    print("\n--- 帮助命令 ---")
    response = await agent.handle_message("test_user", "帮助")
    print(response)

    # 测试新闻命令（需要网络）
    print("\n--- 新闻命令（跳过，需网络连接）---")
    # response = await agent.handle_message("test_user", "新闻")
    # print(response)


if __name__ == "__main__":
    asyncio.run(main())
