#!/usr/bin/env python3
"""
Summarizer Agent
负责生成新闻摘要
"""

from typing import List, Dict, Any
from datetime import datetime
from pathlib import Path
import sys

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from scripts.models import ParsedNews, NewsSummary


class SummarizerAgent:
    """摘要生成Agent"""

    def __init__(self):
        pass

    def summarize_batch(self, news_list: List[ParsedNews]) -> List[NewsSummary]:
        """
        批量生成摘要

        Args:
            news_list: ParsedNews列表

        Returns:
            NewsSummary列表
        """
        print(f"开始生成摘要，共 {len(news_list)} 条")

        summaries = []
        for i, news in enumerate(news_list):
            try:
                summary = self.summarize(news)
                summaries.append(summary)

                # 进度显示
                if (i + 1) % 10 == 0:
                    print(f"  已生成 {i + 1}/{len(news_list)} 条")

            except Exception as e:
                print(f"  生成第 {i + 1} 条失败: {e}")
                # 创建空摘要
                summaries.append(NewsSummary(
                    news_id=news.id,
                    title_summary="",
                    brief_summary="摘要生成失败",
                    detail_summary="",
                    source_citation=news.source
                ))

        print(f"  摘要生成完成: {len(summaries)} 条")
        return summaries

    def summarize(self, news: ParsedNews) -> NewsSummary:
        """
        生成单条新闻摘要

        Args:
            news: ParsedNews对象

        Returns:
            NewsSummary对象
        """
        from skills.generate_summary.main import generate_all_summaries

        summary_data = generate_all_summaries(
            content=news.content or news.summary,
            title=news.title,
            source=news.source
        )

        return NewsSummary(
            news_id=news.id,
            title_summary=summary_data["title_summary"],
            brief_summary=summary_data["brief_summary"],
            detail_summary=summary_data["detail_summary"],
            qa_pairs=summary_data.get("qa_pairs", []),
            source_citation=news.source or summary_data.get("source", ""),
            generated_at=datetime.now()
        )

    def generate_title_summary(self, news: ParsedNews, max_length: int = 15) -> str:
        """生成标题级摘要"""
        from skills.generate_summary.main import generate_title_summary

        return generate_title_summary(news.title, max_length)

    def generate_brief_summary(self, news: ParsedNews, max_length: int = 50) -> str:
        """生成要点摘要"""
        from skills.generate_summary.main import generate_brief_summary

        content = news.content or news.summary
        return generate_brief_summary(content, max_length)

    def generate_detail_summary(self, news: ParsedNews, max_length: int = 200) -> str:
        """生成详细摘要"""
        from skills.generate_summary.main import generate_detail_summary

        content = news.content or news.summary
        return generate_detail_summary(content, max_length)

    def generate_qa_pairs(
        self,
        news: ParsedNews,
        num_pairs: int = 3
    ) -> List[Dict[str, str]]:
        """生成问答对"""
        from skills.generate_summary.main import generate_qa_pairs

        content = news.content or news.summary
        return generate_qa_pairs(content, news.title, num_pairs)

    def format_for_qq(self, news: ParsedNews, summary: NewsSummary) -> str:
        """
        格式化QQ推送消息

        Args:
            news: ParsedNews对象
            summary: NewsSummary对象

        Returns:
            格式化的消息文本
        """
        # 格式化时间
        time_ago = self._format_time_ago(news.published_at) if news.published_at else "未知"

        # 格式化质量星级
        quality = self._format_quality(news.quality_score)

        # 格式化分类
        category = news.categories[0] if news.categories else "综合"

        # 构建消息
        message = f"""📰 [{category}] {summary.title_summary}

{summary.brief_summary}

🔗 来源: {summary.source_citation}
🕐 {time_ago}
📊 质量: {quality}

回复「详情{news.id[-6:]}」查看完整摘要"""

        return message

    def _format_time_ago(self, dt: datetime) -> str:
        """格式化时间差"""
        if not dt:
            return "未知"

        now = datetime.now()
        delta = now - dt

        seconds = int(delta.total_seconds())

        if seconds < 60:
            return f"{seconds}秒前"
        elif seconds < 3600:
            minutes = int(seconds / 60)
            return f"{minutes}分钟前"
        elif seconds < 86400:
            hours = int(seconds / 3600)
            return f"{hours}小时前"
        else:
            days = int(seconds / 86400)
            return f"{days}天前"

    def _format_quality(self, score: float) -> str:
        """格式化质量星级"""
        stars = int(score * 5)
        return "★" * stars + "☆" * (5 - stars)


def main():
    """测试摘要生成功能"""
    print("=" * 50)
    print("Summarizer Agent 测试")
    print("=" * 50)

    summarizer = SummarizerAgent()

    # 模拟新闻数据
    test_news = ParsedNews(
        id="test-news-001",
        title="OpenAI发布GPT-5：革命性的多模态AI能力提升",
        content="""OpenAI在今日凌晨发布了其最新的大语言模型GPT-5，这是继GPT-4发布一年多以来的重大更新。GPT-5在多个方面实现了突破性进展。

首先，GPT-5具备了真正的多模态能力，不仅可以处理文本，还可以理解和生成图像、视频和音频内容。OpenAI CEO Sam Altman表示，这是"通向通用人工智能的重要一步"。

其次，在推理能力方面，GPT-5在各项基准测试中都取得了SOTA成绩。在数学奥林匹克竞赛中，GPT-5解决了95%的问题，远超GPT-4的67%。

第三，GPT-5的训练效率大幅提升，能耗降低了40%。这得益于OpenAI开发的新型训练算法。

专家分析认为，GPT-5的发布将加速AI在各行业的应用落地。""",
        source="TechCrunch",
        published_at=datetime.now(),
        categories=["AI", "科技"],
        language="zh",
        quality_score=0.85
    )

    # 生成摘要
    print("\n生成摘要...")
    summary = summarizer.summarize(test_news)

    print(f"\n--- 摘要结果 ---")
    print(f"标题摘要: {summary.title_summary}")
    print(f"要点摘要: {summary.brief_summary}")
    print(f"详细摘要: {summary.detail_summary}")
    print(f"问答对: {summary.qa_pairs}")

    # 格式化QQ消息
    print("\n--- QQ推送格式 ---")
    qq_message = summarizer.format_for_qq(test_news, summary)
    print(qq_message)


if __name__ == "__main__":
    main()
