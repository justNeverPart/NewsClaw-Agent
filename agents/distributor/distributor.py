#!/usr/bin/env python3
"""
Distributor Agent
负责消息分发和QQ推送
"""

from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, time
import json
import sys
import yaml
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from scripts.models import ParsedNews, NewsSummary, UserPreferences
from scripts.db import PushRecordDB, NewsDatabase


class DistributorAgent:
    """消息分发Agent"""

    def __init__(self, config_path: str = None):
        self.push_db = PushRecordDB()
        self.news_db = NewsDatabase()
        self.config_path = config_path or "config/user_preferences.yaml"
        self._user_prefs = self._load_user_prefs()

    def _load_user_prefs(self) -> UserPreferences:
        """从YAML文件加载用户偏好"""
        config_file = Path(self.config_path)
        if not config_file.exists():
            return UserPreferences(user_id="default_user")

        try:
            with open(config_file, "r", encoding="utf-8") as f:
                config = yaml.safe_load(f)

            return UserPreferences(
                user_id=config.get("user_id", "default_user"),
                interests=config.get("interests", ["AI", "体育", "科技"]),
                blocked_sources=config.get("blocked_sources", []),
                push_times=config.get("push_times", ["08:00", "12:00", "18:00"]),
                quiet_hours=config.get("quiet_hours", {"start": "22:00", "end": "08:00"}),
                language_preference=config.get("language_preference", "zh"),
                max_daily_push=config.get("max_daily_push", 3),
                push_enabled=config.get("push_enabled", True)
            )
        except Exception as e:
            print(f"加载用户配置失败: {e}")
            return UserPreferences(user_id="default_user")

    def push_daily_digest(
        self,
        news_with_summaries: List[Tuple[ParsedNews, NewsSummary]],
        user_id: str = "default"
    ) -> Dict[str, Any]:
        """
        推送每日摘要

        Args:
            news_with_summaries: [(ParsedNews, NewsSummary), ...] 新闻和摘要列表
            user_id: 用户ID

        Returns:
            推送结果统计
        """
        print(f"\n开始推送每日摘要给用户 {user_id}...")

        # 获取用户偏好
        prefs = self._get_user_prefs(user_id)

        # 检查推送开关
        if not prefs.push_enabled:
            print("  推送已关闭")
            return {"status": "skipped", "reason": "push_disabled"}

        # 检查免打扰时段
        if self._in_quiet_hours(prefs):
            print("  当前在免打扰时段")
            return {"status": "skipped", "reason": "quiet_hours"}

        # 检查今日推送上限
        today_count = self.push_db.get_today_push_count(user_id)
        remaining = prefs.max_daily_push - today_count

        if remaining <= 0:
            print(f"  今日推送已达上限 ({prefs.max_daily_push}条)")
            return {"status": "skipped", "reason": "daily_limit_reached"}

        print(f"  今日已推送 {today_count} 条，剩余 {remaining} 条配额")

        # 按分类均匀采样，确保多分类推送
        to_push = self._diversify_by_category(news_with_summaries, remaining)

        # 执行推送
        pushed = 0
        failed = 0

        from skills.push_qq.main import send_qq_message

        for news, summary in to_push:
            try:
                # 构建消息
                message = self._build_push_message(news, summary)

                # 发送
                result = send_qq_message(user_id, message)

                if result.get("success"):
                    # 记录推送
                    self.push_db.create_record({
                        "id": "",
                        "user_id": user_id,
                        "news_id": news.id,
                        "push_time": datetime.now().isoformat(),
                        "status": "sent"
                    })
                    pushed += 1
                    print(f"  ✓ {news.title[:30]}...")
                else:
                    failed += 1
                    print(f"  ✗ {news.title[:30]}... - {result.get('message')}")

            except Exception as e:
                failed += 1
                print(f"  ✗ 推送异常: {e}")

        print(f"\n  推送完成: 成功 {pushed} 条, 失败 {failed} 条")

        return {
            "status": "success",
            "pushed_count": pushed,
            "failed_count": failed,
            "total_count": len(to_push)
        }

    def _diversify_by_category(
        self,
        news_with_summaries: List[Tuple[ParsedNews, NewsSummary]],
        max_count: int
    ) -> List[Tuple[ParsedNews, NewsSummary]]:
        """
        按分类均匀采样，确保多分类推送

        Args:
            news_with_summaries: 新闻和摘要列表
            max_count: 最大推送数量

        Returns:
            均匀分布的新闻列表
        """
        if not news_with_summaries:
            return []


        # 按分类分组
        categories: Dict[str, List[Tuple[ParsedNews, NewsSummary]]] = {}
        for news, summary in news_with_summaries:
            cat = news.categories[0] if news.categories else "其他"
            if cat not in categories:
                categories[cat] = []
            categories[cat].append((news, summary))

        # 每个分类最多分配数量（至少1条，如果该分类有的话）
        cat_count = len(categories)
        per_cat = max(1, max_count // cat_count)

        result = []
        for cat, items in categories.items():
            # 每类取质量最好的 per_cat 条
            selected = items[:per_cat]
            result.extend(selected)

        # 按质量分数排序后截断
        result.sort(key=lambda x: x[0].quality_score, reverse=True)
        return result[:max_count]

    def _get_user_prefs(self, user_id: str = None) -> UserPreferences:
        """获取用户偏好"""
        return self._user_prefs

    def _in_quiet_hours(self, prefs: UserPreferences) -> bool:
        """检查是否在免打扰时段"""
        if not prefs.quiet_hours:
            return False

        now = datetime.now()
        current_time = now.time()

        # 解析免打扰时段
        start_str = prefs.quiet_hours.get("start", "08:00")
        end_str = prefs.quiet_hours.get("end", "08:00")

        try:
            start = time(int(start_str.split(":")[0]), int(start_str.split(":")[1]))
            end = time(int(end_str.split(":")[0]), int(end_str.split(":")[1]))
        except Exception:
            return False

        # 判断是否在免打扰时段
        if start <= end:
            # 同一天，如 09:00-17:00
            return start <= current_time <= end
        else:
            # 跨天，如 22:00-08:00
            return current_time >= start or current_time <= end

    def _build_push_message(self, news: ParsedNews, summary: NewsSummary) -> str:
        """构建推送消息"""
        # 格式化时间
        time_ago = self._format_time_ago(news.published_at) if news.published_at else "未知"

        # 格式化质量星级
        quality = self._format_quality(news.quality_score)

        # 格式化分类
        category = news.categories[0] if news.categories else "综合"

        # 获取摘要ID后6位作为命令
        news_id_short = news.id[-6:] if len(news.id) >= 6 else news.id

        # 构建消息
        message = f"""📰 [{category}] {summary.title_summary}

{summary.detail_summary}

🔗 来源: {summary.source_citation}
🕐 {time_ago}
📊 质量: {quality}

"""

# 回复「详情{news_id_short}」查看完整
        return message

    def _format_time_ago(self, dt: datetime) -> str:
        """格式化时间差"""
        if not dt:
            return "未知"

        now = datetime.now()
        # 确保时间戳是naive的以便比较
        if dt.tzinfo is not None:
            dt = dt.replace(tzinfo=None)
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

    def handle_feedback(self, user_id: str, command: str) -> str:
        """处理用户反馈"""
        command = command.strip()

        # 详情命令
        if command.startswith("详情"):
            news_id_part = command[2:].strip()
            return self._get_news_detail(user_id, news_id_part)

        # 取消推送
        if command in ["取消", "取消推送", "stop"]:
            return self._disable_push(user_id)

        # 恢复推送
        if command in ["恢复", "恢复推送", "start", "resume"]:
            return self._enable_push(user_id)

        # 设置偏好
        if command.startswith("设置偏好"):
            interests = command[4:].strip()
            return self._set_interests(user_id, interests)

        # 帮助
        if command in ["帮助", "help"]:
            return self._get_help_text()

        return "未知命令，发送「帮助」查看可用命令"

    def _get_news_detail(self, user_id: str, news_id_part: str) -> str:
        """获取新闻详情"""
        # 尝试从推送记录中找到对应新闻
        records = self.push_db.get_user_records(user_id, limit=50)

        news_id = None
        for record in records:
            if record.get("news_id", "").endswith(news_id_part):
                news_id = record["news_id"]
                break

        if not news_id:
            # 尝试直接搜索
            news_data = self.news_db.get_recent_news(hours=168, limit=100)  # 最近7天
            for news in news_data:
                if news.get("id", "").endswith(news_id_part):
                    news_id = news["id"]
                    break

        if not news_id:
            return f"未找到对应的新闻，ID: {news_id_part}"

        # 获取新闻详情
        news_data = self.news_db.get_news_by_id(news_id)
        if not news_data:
            return f"新闻详情不存在: {news_id}"

        # 获取详细摘要
        from agents.summarizer.summarizer import SummarizerAgent
        summarizer = SummarizerAgent()

        news = ParsedNews.from_db_dict(news_data)
        summary = summarizer.summarize(news)

        # 构建详情消息
        detail = f"""📰 {news.title}

{summary.detail_summary}

🔗 原文: {news.source_url}

📅 发布时间: {news.published_at.strftime('%Y-%m-%d %H:%M') if news.published_at else '未知'}
📊 质量评分: {self._format_quality(news.quality_score)}

--- 关键问答 ---
"""
        for i, qa in enumerate(summary.qa_pairs, 1):
            detail += f"Q{i}: {qa['Q']}\nA{i}: {qa['A']}\n\n"

        return detail

    def _disable_push(self, user_id: str) -> str:
        """关闭推送"""
        self._user_prefs.push_enabled = False
        self._save_user_prefs()
        return "已关闭新闻推送。\n发送「恢复推送」重新开启。"

    def _enable_push(self, user_id: str) -> str:
        """开启推送"""
        self._user_prefs.push_enabled = True
        self._save_user_prefs()
        return "已恢复新闻推送，将继续为您推送精选内容。"

    def _set_interests(self, user_id: str, interests: str) -> str:
        """设置兴趣标签"""
        if not interests:
            # 显示当前设置
            prefs = self._get_user_prefs(user_id)
            return f"当前关注领域: {', '.join(prefs.interests)}\n\n发送「设置偏好 AI,体育」更新"

        interest_list = [i.strip() for i in interests.split(",") if i.strip()]

        if not interest_list:
            return "请提供有效的兴趣标签，如：设置偏好 AI,体育,科技"

        self._user_prefs.interests = interest_list
        self._save_user_prefs()
        return f"已更新关注领域: {', '.join(interest_list)}"

    def _save_user_prefs(self):
        """保存用户偏好到YAML文件"""
        try:
            config = {
                "user_id": self._user_prefs.user_id,
                "interests": self._user_prefs.interests,
                "blocked_sources": self._user_prefs.blocked_sources,
                "push_times": self._user_prefs.push_times,
                "quiet_hours": self._user_prefs.quiet_hours,
                "language_preference": self._user_prefs.language_preference,
                "max_daily_push": self._user_prefs.max_daily_push,
                "push_enabled": self._user_prefs.push_enabled
            }
            with open(self.config_path, "w", encoding="utf-8") as f:
                yaml.dump(config, f, allow_unicode=True, default_flow_style=False)
        except Exception as e:
            print(f"保存用户配置失败: {e}")

    def _get_help_text(self) -> str:
        """获取帮助文本"""
        return """📰 新闻推送系统帮助

【获取新闻】
• 新闻 - 获取最新摘要
• 新闻 [分类] - 获取指定分类，如「新闻 AI」

【新闻详情】
• 详情[ID] - 查看新闻详情，如「详情 abc123」

【推送控制】
• 取消推送 - 暂停推送
• 恢复推送 - 恢复推送

【偏好设置】
• 设置偏好 - 查看当前设置
• 设置偏好 [标签] - 更新关注领域，如「设置偏好 AI,体育」

【其他】
• 帮助 - 显示本帮助"""


def main():
    """测试分发功能"""
    print("=" * 50)
    print("Distributor Agent 测试")
    print("=" * 50)

    distributor = DistributorAgent()

    # 测试帮助命令
    print("\n--- 帮助文本 ---")
    print(distributor.handle_feedback("test_user", "帮助"))

    # 测试设置偏好
    print("\n--- 设置偏好 ---")
    print(distributor.handle_feedback("test_user", "设置偏好 AI,体育,科技"))


if __name__ == "__main__":
    main()
