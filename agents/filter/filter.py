#!/usr/bin/env python3
"""
Filter Agent
负责新闻质量评分和筛选
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import yaml
from pathlib import Path
import sys

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from scripts.models import ParsedNews


class FilterAgent:
    """质量筛选Agent"""

    def __init__(self, config_path: str = None):
        self.config_path = config_path or "config/user_preferences.yaml"
        self.rules = self._load_rules()

    def _load_rules(self) -> Dict[str, Any]:
        """加载筛选规则"""
        config_file = Path("config/user_preferences.yaml")
        if config_file.exists():
            with open(config_file, "r", encoding="utf-8") as f:
                config = yaml.safe_load(f)
                return config.get("filter_rules", {})

        # 默认规则
        return {
            "min_quality_score": 0.6,
            "min_content_length": 200,
            "max_age_hours": 24,
            "require_image": False,
            "languages": ["zh", "en"],
            "blocked_keywords": []
        }

    def filter_batch(self, news_list: List[ParsedNews]) -> List[ParsedNews]:
        """
        批量筛选新闻

        Args:
            news_list: ParsedNews列表

        Returns:
            筛选后的新闻列表（按质量分数排序）
        """
        print(f"开始筛选，共 {len(news_list)} 条")

        # 1. 基础规则过滤
        filtered = self._apply_basic_filters(news_list)
        print(f"  基础过滤后: {len(filtered)} 条")

        # 2. 质量评分
        for news in filtered:
            if news.quality_score == 0:
                self.score_news(news)

        # 3. 质量阈值筛选
        min_score = self.rules.get("min_quality_score", 0.6)
        quality_filtered = [n for n in filtered if n.quality_score >= min_score]
        print(f"  质量筛选后 (≥{min_score}): {len(quality_filtered)} 条")

        # 4. 按质量分数排序
        quality_filtered.sort(key=lambda x: x.quality_score, reverse=True)

        return quality_filtered

    def _apply_basic_filters(self, news_list: List[ParsedNews]) -> List[ParsedNews]:
        """应用基础过滤规则"""
        filtered = []

        for news in news_list:
            # if self._passes_basic_filters(news):
            #     filtered.append(news)
            filtered.append(news)

        return filtered

    def _passes_basic_filters(self, news: ParsedNews) -> bool:
        """检查新闻是否通过基础过滤"""
        # 1. 内容长度检查
        min_length = self.rules.get("min_content_length", 200)
        if len(news.content) < min_length:
            return False

        # 2. 时效性检查
        max_age = self.rules.get("max_age_hours", 24)
        if news.published_at:
            now = datetime.now()
            published_at = news.published_at
            if published_at.tzinfo is not None:
                published_at = published_at.replace(tzinfo=None)
            age = now - published_at
            if age > timedelta(hours=max_age):
                return False

        # 3. 语言检查
        languages = self.rules.get("languages", ["zh", "en"])
        if news.language not in languages:
            return False

        # 4. 屏蔽关键词检查
        blocked = self.rules.get("blocked_keywords", [])
        title_lower = news.title.lower()
        content_lower = news.content.lower()

        for keyword in blocked:
            if keyword.lower() in title_lower or keyword.lower() in content_lower:
                return False

        # 5. 图片检查（可选）
        if self.rules.get("require_image", False):
            if not news.images:
                return False

        return True

    def score_news(self, news: ParsedNews) -> float:
        """计算并设置新闻质量分数"""
        from skills.score_quality.main import calculate_quality_score

        score = calculate_quality_score(
            content=news.content,
            title=news.title,
            published_at=news.published_at,
            images=news.images,
            keywords=news.keywords
        )

        news.quality_score = score
        return score

    def filter_by_quality(self, news_list: List[ParsedNews], min_score: float = None) -> List[ParsedNews]:
        """按质量分数筛选"""
        if min_score is None:
            min_score = self.rules.get("min_quality_score", 0.6)

        # 先评分
        for news in news_list:
            if news.quality_score == 0:
                self.score_news(news)

        # 筛选
        filtered = [n for n in news_list if n.quality_score >= min_score]
        filtered.sort(key=lambda x: x.quality_score, reverse=True)

        return filtered

    def filter_by_relevance(
        self,
        news_list: List[ParsedNews],
        user_interests: List[str]
    ) -> List[ParsedNews]:
        """按相关性筛选"""
        relevant = []

        for news in news_list:
            # 检查分类匹配
            if any(interest in news.categories for interest in user_interests):
                relevant.append(news)
                continue

            # 检查关键词匹配
            content_text = " ".join(news.keywords).lower()
            if any(interest.lower() in content_text for interest in user_interests):
                relevant.append(news)
                continue

            # 检查标题匹配
            title_lower = news.title.lower()
            if any(interest.lower() in title_lower for interest in user_interests):
                relevant.append(news)

        return relevant

    def filter_by_category(
        self,
        news_list: List[ParsedNews],
        category: str
    ) -> List[ParsedNews]:
        """按分类筛选"""
        return [n for n in news_list if category in n.categories]

    def get_statistics(self, news_list: List[ParsedNews]) -> Dict[str, Any]:
        """获取新闻列表统计信息"""
        if not news_list:
            return {"count": 0}

        # 质量分布
        quality_ranges = {
            "0.0-0.2": 0,
            "0.2-0.4": 0,
            "0.4-0.6": 0,
            "0.6-0.8": 0,
            "0.8-1.0": 0
        }

        for news in news_list:
            score = news.quality_score
            if score < 0.2:
                quality_ranges["0.0-0.2"] += 1
            elif score < 0.4:
                quality_ranges["0.2-0.4"] += 1
            elif score < 0.6:
                quality_ranges["0.4-0.6"] += 1
            elif score < 0.8:
                quality_ranges["0.6-0.8"] += 1
            else:
                quality_ranges["0.8-1.0"] += 1

        # 分类分布
        categories = {}
        for news in news_list:
            for cat in news.categories:
                categories[cat] = categories.get(cat, 0) + 1

        # 语言分布
        languages = {}
        for news in news_list:
            lang = news.language
            languages[lang] = languages.get(lang, 0) + 1

        return {
            "count": len(news_list),
            "quality_distribution": quality_ranges,
            "categories_distribution": categories,
            "languages_distribution": languages,
            "avg_quality": sum(n.quality_score for n in news_list) / len(news_list),
            "with_images": sum(1 for n in news_list if n.images),
            "avg_content_length": sum(len(n.content) for n in news_list) / len(news_list)
        }


def main():
    """测试筛选功能"""
    print("=" * 50)
    print("Filter Agent 测试")
    print("=" * 50)

    filter_agent = FilterAgent()
    print(f"\n筛选规则: {filter_agent.rules}")

    # 模拟数据
    test_news = [
        ParsedNews(
            id=f"test{i}",
            title=f"测试新闻标题 {i}",
            content="这是一段测试新闻的正文内容。" * 20,
            published_at=datetime.now() - timedelta(hours=i),
            language="zh",
            categories=["AI"],
            keywords=["人工智能", "测试"]
        )
        for i in range(10)
    ]

    # 筛选
    print("\n开始筛选...")
    filtered = filter_agent.filter_batch(test_news)

    # 统计
    stats = filter_agent.get_statistics(filtered)
    print(f"\n筛选结果统计: {stats}")

    print(f"\n通过筛选: {len(filtered)} 条")
    for news in filtered[:3]:
        print(f"  - {news.title[:30]}... (质量: {news.quality_score:.2f})")


if __name__ == "__main__":
    main()
