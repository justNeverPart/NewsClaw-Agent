#!/usr/bin/env python3
"""
每日新闻摘要定时任务脚本
执行完整的新闻采集→解析→筛选→摘要→推送流程
"""

import asyncio
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.collector.collector import CollectorAgent
from agents.parser.parser import ParserAgent
from agents.filter.filter import FilterAgent
from agents.summarizer.summarizer import SummarizerAgent
from agents.distributor.distributor import DistributorAgent
from scripts.db import NewsDatabase


async def run_daily_digest(user_id: str = "default") -> dict:
    """
    执行每日摘要流程

    Args:
        user_id: 推送目标用户ID

    Returns:
        执行结果统计
    """
    print("=" * 60)
    print("  📰 每日新闻摘要任务开始")
    print("=" * 60)

    start_time = asyncio.get_event_loop().time()

    result = {
        "status": "started",
        "collected": 0,
        "parsed": 0,
        "filtered": 0,
        "summarized": 0,
        "pushed": 0,
        "error": None
    }

    try:
        # 1. 采集阶段
        print("\n[1/6] 📡 采集新闻...")
        collector = CollectorAgent()
        raw_items = await collector.fetch_all()
        result["collected"] = len(raw_items)
        print(f"        采集到 {len(raw_items)} 条原始新闻")

        if not raw_items:
            result["status"] = "no_news"
            print("        无新新闻，退出")
            return result

        # 2. 解析阶段
        print("\n[2/6] 📝 解析内容...")
        parser = ParserAgent()
        parsed_news = parser.parse_batch(raw_items)
        result["parsed"] = len(parsed_news)
        print(f"        解析成功 {len(parsed_news)} 条")

        if not parsed_news:
            result["status"] = "parse_failed"
            print("        解析失败，退出")
            return result

        # 3. 存储原始新闻
        print("\n[3/6] 💾 存储新闻...")
        db = NewsDatabase()
        stored = 0
        for news in parsed_news:
            if db.insert_news(news.to_db_dict()):
                stored += 1
        print(f"        新增存储 {stored} 条")

        # 4. 质量筛选
        print("\n[4/6] 🔍 质量筛选...")
        filter_agent = FilterAgent()
        filtered_news = filter_agent.filter_batch(parsed_news)
        result["filtered"] = len(filtered_news)
        print(f"        筛选后 {len(filtered_news)} 条高质量新闻")

        if not filtered_news:
            result["status"] = "filter_failed"
            print("        无高质量新闻，退出")
            return result

        # 5. 生成摘要
        print("\n[5/6] ✍️ 生成摘要...")
        summarizer = SummarizerAgent()
        summaries = summarizer.summarize_batch(filtered_news)
        result["summarized"] = len(summaries)
        print(f"        生成 {len(summaries)} 条摘要")

        # 6. 推送分发
        print("\n[6/6] 📤 推送分发...")
        distributor = DistributorAgent()
        news_with_summaries = list(zip(filtered_news, summaries))
        push_result = distributor.push_daily_digest(news_with_summaries, user_id)
        result["push_result"] = push_result
        result["pushed"] = push_result.get("pushed_count", 0)

        # 完成
        elapsed = asyncio.get_event_loop().time() - start_time
        result["status"] = "completed"
        result["elapsed_seconds"] = round(elapsed, 2)

        print("\n" + "=" * 60)
        print(f"  ✅ 每日新闻摘要任务完成")
        print(f"     采集: {result['collected']} | 解析: {result['parsed']}")
        print(f"     筛选: {result['filtered']} | 推送: {result['pushed']}")
        print(f"     耗时: {result['elapsed_seconds']}秒")
        print("=" * 60)

    except Exception as e:
        result["status"] = "error"
        result["error"] = str(e)
        print(f"\n❌ 任务执行失败: {e}")

    return result


async def run_category_digest(category: str, user_id: str = "default") -> dict:
    """
    执行指定分类的摘要

    Args:
        category: 新闻分类
        user_id: 推送目标用户ID

    Returns:
        执行结果统计
    """
    print(f"\n{'=' * 60}")
    print(f"  📰 {category} 分类新闻任务")
    print("=" * 60)

    result = {
        "status": "started",
        "category": category,
        "collected": 0,
        "error": None
    }

    try:
        # 采集
        collector = CollectorAgent()
        raw_items = await collector.fetch_category(category)
        result["collected"] = len(raw_items)

        if not raw_items:
            result["status"] = "no_news"
            return result

        # 解析
        parser = ParserAgent()
        parsed_news = parser.parse_batch(raw_items[:20])

        if not parsed_news:
            result["status"] = "parse_failed"
            return result

        # 筛选
        filter_agent = FilterAgent()
        filtered_news = filter_agent.filter_batch(parsed_news)

        if not filtered_news:
            result["status"] = "filter_failed"
            return result

        # 摘要
        summarizer = SummarizerAgent()
        summaries = summarizer.summarize_batch(filtered_news[:5])

        # 推送
        distributor = DistributorAgent()
        news_with_summaries = list(zip(filtered_news, summaries))
        push_result = distributor.push_daily_digest(news_with_summaries, user_id)
        result["pushed"] = push_result.get("pushed_count", 0)
        result["status"] = "completed"

        print(f"\n✅ {category} 分类完成，推送 {result['pushed']} 条")

    except Exception as e:
        result["status"] = "error"
        result["error"] = str(e)
        print(f"\n❌ 任务失败: {e}")

    return result


def main():
    """命令行入口"""
    import argparse

    parser = argparse.ArgumentParser(description='每日新闻摘要任务')
    parser.add_argument("--category", "-c", help="指定分类（可选）")
    parser.add_argument("--user_id", "-u", default="AB0705E2E9F3A8D93D89423E80CF7F4A", help="用户ID")

    args = parser.parse_args()

    if args.category:
        result = asyncio.run(run_category_digest(args.category, args.user_id))
    else:
        result = asyncio.run(run_daily_digest(args.user_id))

    # 输出JSON结果
    import json
    print(f"\n📊 执行结果:")
    print(json.dumps(result, ensure_ascii=False, indent=2, default=str))

    # 返回退出码
    if result["status"] == "completed":
        sys.exit(0)
    else:
        sys.exit(1)


if __name__ == "__main__":
    main()
