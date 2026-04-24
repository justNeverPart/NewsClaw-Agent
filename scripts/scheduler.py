#!/usr/bin/env python3
"""
定时任务调度器
使用APScheduler实现定时任务
"""

import asyncio
from datetime import datetime
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    from apscheduler.schedulers.asyncio import AsyncIOScheduler
    from apscheduler.triggers.cron import CronTrigger
    APSCHEDULER_AVAILABLE = True
except ImportError:
    APSCHEDULER_AVAILABLE = False
    print("Warning: apscheduler not installed. Scheduler will run in basic mode.")


async def run_daily_digest_task():
    """执行每日摘要任务"""
    from scripts.run_daily_digest import run_daily_digest

    print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 定时任务: 每日新闻摘要")
    try:
        result = await run_daily_digest()
        return result
    except Exception as e:
        print(f"任务执行失败: {e}")
        return {"status": "error", "error": str(e)}


def setup_scheduler() -> Optional[Any]:
    """
    配置定时任务

    Returns:
        scheduler实例或None
    """
    if not APSCHEDULER_AVAILABLE:
        return None

    scheduler = AsyncIOScheduler()

    # 早间推送 (8:00)
    scheduler.add_job(
        run_daily_digest_task,
        CronTrigger(hour=8, minute=0),
        id="morning_digest",
        name="早间新闻推送",
        misfire_grace_time=3600  # 1小时容错
    )

    # 午间推送 (12:00)
    scheduler.add_job(
        run_daily_digest_task,
        CronTrigger(hour=12, minute=0),
        id="noon_digest",
        name="午间新闻推送",
        misfire_grace_time=3600
    )

    # 晚间推送 (18:00)
    scheduler.add_job(
        run_daily_digest_task,
        CronTrigger(hour=18, minute=0),
        id="evening_digest",
        name="晚间新闻推送",
        misfire_grace_time=3600
    )

    # 数据更新 (每2小时)
    scheduler.add_job(
        update_news_data_task,
        CronTrigger(minute=30),
        id="data_update",
        name="新闻数据更新",
        misfire_grace_time=1800
    )

    return scheduler


async def update_news_data_task():
    """更新新闻数据（后台采集，不推送）"""
    print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 后台任务: 数据更新")
    # 可选：实现后台数据更新逻辑
    # 目前由每日摘要任务处理


async def run_scheduler_continuously():
    """持续运行调度器"""
    if not APSCHEDULER_AVAILABLE:
        print("APScheduler not available. Running in manual mode.")
        print("Use 'python scripts/run_daily_digest.py' to run manually.")
        return

    scheduler = setup_scheduler()
    if not scheduler:
        return

    scheduler.start()
    print("\n" + "=" * 60)
    print("  ⏰ 定时任务调度器已启动")
    print("=" * 60)
    print("\n已配置的任务:")
    print("  • 08:00 - 早间新闻推送")
    print("  • 12:00 - 午间新闻推送")
    print("  • 18:00 - 晚间新闻推送")
    print("  • 每30分钟 - 数据更新")
    print("\n按 Ctrl+C 停止\n")

    try:
        # 保持运行
        while True:
            await asyncio.sleep(60)
    except (KeyboardInterrupt, SystemExit):
        scheduler.shutdown()
        print("\n调度器已停止")


def start_scheduler():
    """启动调度器"""
    try:
        asyncio.run(run_scheduler_continuously())
    except KeyboardInterrupt:
        print("\n调度器已退出")


def list_jobs():
    """列出已配置的任务"""
    if not APSCHEDULER_AVAILABLE:
        print("APScheduler not available")
        return

    scheduler = setup_scheduler()
    if scheduler:
        print("\n已配置的任务:")
        for job in scheduler.get_jobs():
            print(f"  • {job.name} (ID: {job.id})")
            print(f"    Next run: {job.next_run_time}")
    else:
        print("无法获取任务列表")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description='新闻推送调度器')
    parser.add_argument("--list", "-l", action="store_true", help="列出已配置的任务")
    parser.add_argument("--now", "-n", action="store_true", help="立即运行一次每日摘要")

    args = parser.parse_args()

    if args.list:
        list_jobs()
    elif args.now:
        asyncio.run(run_daily_digest_task())
    else:
        start_scheduler()
