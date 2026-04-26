#!/usr/bin/env python3
"""
NewsClaw 后台调度器
读取 user_preferences.yaml 中的 push_times，按时执行每日摘要推送
"""

import asyncio
import sys
import os
import time
import signal
import yaml
from pathlib import Path
from datetime import datetime, timedelta

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from scripts.run_daily_digest import run_daily_digest


CONFIG_PATH = Path(__file__).parent.parent / "config" / "user_preferences.yaml"
LOG_PATH = Path(__file__).parent.parent / "data" / "scheduler.log"
PID_PATH = Path(__file__).parent.parent / "data" / "scheduler.pid"


def log(msg: str):
    """写入日志"""
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}\n"
    with open(LOG_PATH, "a") as f:
        f.write(line)
    print(line.rstrip())


def load_push_times() -> list:
    """从配置文件加载推送时间列表"""
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)
        return config.get("push_times", [])
    except Exception as e:
        log(f"加载配置失败: {e}")
        return []


def parse_time(t: str) -> tuple:
    """解析 HH:MM 格式，返回 (hour, minute)"""
    parts = t.split(":")
    return int(parts[0]), int(parts[1])


def next_run_time(push_times: list) -> datetime:
    """计算下一次推送时间"""
    now = datetime.now()
    for pt in push_times:
        h, m = parse_time(pt)
        t = now.replace(hour=h, minute=m, second=0, microsecond=0)
        if t > now:
            return t
    # 全部是今天已过的时间，取明天第一个
    pt = push_times[0]
    h, m = parse_time(pt)
    t = (now + timedelta(days=1)).replace(hour=h, minute=m, second=0, microsecond=0)
    return t


def sleep_until(target: datetime):
    """睡眠直到目标时间（可中断）"""
    while True:
        diff = (target - datetime.now()).total_seconds()
        if diff <= 0:
            return
        # 最多睡眠1分钟，以便检查配置更新
        sleep_sec = min(60, diff)
        time.sleep(sleep_sec)


class Scheduler:
    def __init__(self):
        self.running = True
        self.user_id = ""
        # 加载用户配置中的 user_id
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                cfg = yaml.safe_load(f)
            self.user_id = cfg.get("user_id", self.user_id)
        except:
            pass

    def stop(self, signum, frame):
        log("收到停止信号，退出...")
        self.running = False

    def run(self):
        """主循环"""
        log(f"NewsClaw 调度器启动 (PID={os.getpid()})")

        # 写入 PID 文件
        with open(PID_PATH, "w") as f:
            f.write(str(os.getpid()))

        while self.running:
            push_times = load_push_times()
            if not push_times:
                log("无推送时间配置，1小时后重试")
                time.sleep(3600)
                continue

            next_time = next_run_time(push_times)
            log(f"下一次推送: {next_time.strftime('%Y-%m-%d %H:%M')}")

            # 睡眠直到推送时间
            sleep_until(next_time)

            if not self.running:
                break

            # 执行推送
            log(f"开始执行每日摘要推送...")
            try:
                result = asyncio.run(run_daily_digest(self.user_id))
                status = result.get("status", "unknown")
                pushed = result.get("pushed", 0)
                log(f"推送完成: status={status}, pushed={pushed}")
            except Exception as e:
                log(f"推送异常: {e}")

            # 推送完成后，睡眠到下一个时间点（避免重复执行）
            time.sleep(30)


def main():
    # 环境变量
    os.environ.setdefault("QQ_APP_ID", "")
    os.environ.setdefault("QQ_BOT_TOKEN", "")

    # 信号处理
    scheduler = Scheduler()
    signal.signal(signal.SIGTERM, scheduler.stop)
    signal.signal(signal.SIGINT, scheduler.stop)

    scheduler.run()
    log("调度器已退出")


if __name__ == "__main__":
    main()
