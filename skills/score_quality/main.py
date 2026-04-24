#!/usr/bin/env python3
"""
score_quality Skill
计算新闻质量分数
"""

from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import re
import argparse
import json


def calculate_quality_score(
    content: str,
    title: str = "",
    published_at: datetime = None,
    images: List[str] = None,
    keywords: List[str] = None
) -> float:
    """
    计算新闻质量分数（0-1）

    评分维度：
    - 内容完整性 (20%): 正文长度、图片数量
    - 时效性 (25%): 发布时间越近分数越高
    - 信息密度 (20%): 实体提及数量、关键词密度
    - 可读性 (20%): 句子复杂度
    - 标题质量 (15%): 标题长度和完整性

    Args:
        content: 文章正文
        title: 文章标题
        published_at: 发布时间
        images: 图片URL列表
        keywords: 关键词列表

    Returns:
        总分（0-1）
    """
    images = images or []
    keywords = keywords or []

    scores = {
        "completeness": _score_completeness(content, len(images)),
        "timeliness": _score_timeliness(published_at),
        "density": _score_information_density(content, keywords),
        "readability": _score_readability(content),
        "title_quality": _score_title(title)
    }

    # 权重
    weights = {
        "completeness": 0.20,
        "timeliness": 0.25,
        "density": 0.20,
        "readability": 0.20,
        "title_quality": 0.15
    }

    total_score = sum(scores[k] * weights[k] for k in scores)

    # 归一化到0-1
    return min(1.0, max(0.0, round(total_score, 3)))


def get_score_details(
    content: str,
    title: str = "",
    published_at: datetime = None,
    images: List[str] = None,
    keywords: List[str] = None
) -> Dict[str, Any]:
    """
    获取详细的评分信息

    Returns:
        包含总分和各维度分数的字典
    """
    images = images or []
    keywords = keywords or []

    scores = {
        "completeness": _score_completeness(content, len(images)),
        "timeliness": _score_timeliness(published_at),
        "density": _score_information_density(content, keywords),
        "readability": _score_readability(content),
        "title_quality": _score_title(title)
    }

    weights = {
        "completeness": 0.20,
        "timeliness": 0.25,
        "density": 0.20,
        "readability": 0.20,
        "title_quality": 0.15
    }

    total_score = sum(scores[k] * weights[k] for k in scores)

    return {
        "total_score": min(1.0, max(0.0, round(total_score, 3))),
        "dimensions": {
            "completeness": {
                "score": round(scores["completeness"], 3),
                "weight": weights["completeness"],
                "description": "内容完整性（正文长度+图片）"
            },
            "timeliness": {
                "score": round(scores["timeliness"], 3),
                "weight": weights["timeliness"],
                "description": "时效性（发布时间）"
            },
            "density": {
                "score": round(scores["density"], 3),
                "weight": weights["density"],
                "description": "信息密度（关键词+句子数）"
            },
            "readability": {
                "score": round(scores["readability"], 3),
                "weight": weights["readability"],
                "description": "可读性（句子长度）"
            },
            "title_quality": {
                "score": round(scores["title_quality"], 3),
                "weight": weights["title_quality"],
                "description": "标题质量"
            }
        }
    }


def _score_completeness(content: str, image_count: int) -> float:
    """内容完整性评分"""
    # 正文长度评分 (0-0.6)
    length = len(content)
    if length < 100:
        length_score = 0.1
    elif length < 200:
        length_score = 0.2
    elif length < 300:
        length_score = 0.4
    elif length < 500:
        length_score = 0.6
    elif length < 1000:
        length_score = 0.8
    elif length < 2000:
        length_score = 0.9
    else:
        length_score = 1.0

    # 图片评分 (0-0.4)
    # 有1-2张图片最佳，过多或过少都适当扣分
    if image_count == 0:
        image_score = 0.2
    elif image_count == 1:
        image_score = 0.4
    elif image_count == 2:
        image_score = 0.35
    else:
        image_score = 0.3

    return length_score * 0.6 + image_score * 0.4


def _score_timeliness(published_at: datetime) -> float:
    """时效性评分"""
    if not published_at:
        return 0.5  # 无时间信息给中等分

    now = datetime.now()
    # 确保时间戳是naive的以便比较
    if published_at.tzinfo is not None:
        published_at = published_at.replace(tzinfo=None)
    age = now - published_at

    # 处理未来时间
    if age.total_seconds() < 0:
        return 0.9

    if age < timedelta(hours=1):
        return 1.0
    elif age < timedelta(hours=3):
        return 0.95
    elif age < timedelta(hours=6):
        return 0.9
    elif age < timedelta(hours=12):
        return 0.8
    elif age < timedelta(hours=24):
        return 0.6
    elif age < timedelta(days=2):
        return 0.4
    elif age < timedelta(days=3):
        return 0.3
    elif age < timedelta(days=7):
        return 0.2
    else:
        return 0.1


def _score_information_density(content: str, keywords: List[str]) -> float:
    """信息密度评分"""
    if not content:
        return 0.0

    content_lower = content.lower()

    # 关键词密度评分 (0-0.5)
    keyword_count = sum(1 for kw in keywords if kw.lower() in content_lower)
    keyword_density = min(1.0, keyword_count / 5)

    # 句子数量评分 (0-0.5)
    # 按句子分割
    sentences = re.split(r'[.。!！?？\n]', content)
    sentences = [s.strip() for s in sentences if len(s.strip()) > 5]

    if len(sentences) >= 10:
        sentence_score = 1.0
    elif len(sentences) >= 7:
        sentence_score = 0.85
    elif len(sentences) >= 5:
        sentence_score = 0.7
    elif len(sentences) >= 3:
        sentence_score = 0.5
    elif len(sentences) >= 1:
        sentence_score = 0.3
    else:
        sentence_score = 0.2

    return keyword_density * 0.5 + sentence_score * 0.5


def _score_readability(content: str) -> float:
    """可读性评分"""
    if not content:
        return 0.0

    # 按句子分割
    sentences = re.split(r'[.。!！?？]', content)
    sentences = [s.strip() for s in sentences if len(s.strip()) > 3]

    if not sentences:
        return 0.5

    # 计算平均句子长度
    avg_length = sum(len(s) for s in sentences) / len(sentences)

    # 理想句子长度：中文15-40字，英文8-20词
    # 这里简单处理：15-50字为最佳
    if 15 <= avg_length <= 50:
        return 1.0
    elif 10 <= avg_length <= 60:
        return 0.85
    elif 5 <= avg_length <= 80:
        return 0.7
    else:
        return 0.5


def _score_title(title: str) -> float:
    """标题质量评分"""
    if not title:
        return 0.3

    length = len(title)

    # 长度评分 (0-0.5)
    if 10 <= length <= 30:
        length_score = 0.5
    elif 5 <= length < 10:
        length_score = 0.4
    elif 30 < length <= 50:
        length_score = 0.45
    else:
        length_score = 0.3

    # 完整性评分 (0-0.5)
    # 检查是否包含标点符号（感叹号、问号过多可能不好）
    punctuation_count = sum(1 for c in title if c in '!?')
    if punctuation_count == 0:
        punct_score = 0.5
    elif punctuation_count == 1:
        punct_score = 0.45
    else:
        punct_score = 0.3

    # 检查是否包含"最新"、"突发"等时效性词汇
    time_words = ['最新', '突发', '刚刚', '今日', '刚刚', '刚刚消息']
    time_score = 0.3
    for word in time_words:
        if word in title:
            time_score = 0.5
            break

    return length_score * 0.4 + punct_score * 0.3 + time_score * 0.3


def main():
    """命令行入口"""
    parser = argparse.ArgumentParser(description='计算新闻质量分数')
    parser.add_argument("--content", required=True, help="文章正文")
    parser.add_argument("--title", default="", help="文章标题")
    parser.add_argument("--published", help="发布时间 (ISO格式)")
    parser.add_argument("--images_count", type=int, default=0, help="图片数量")
    parser.add_argument("--keywords", help="关键词列表（逗号分隔）")
    parser.add_argument("--details", action="store_true", help="显示详细评分")

    args = parser.parse_args()

    # 解析发布时间
    published = None
    if args.published:
        try:
            published = datetime.fromisoformat(args.published.replace('Z', '+00:00'))
        except Exception:
            pass

    # 解析关键词
    keywords = []
    if args.keywords:
        keywords = [k.strip() for k in args.keywords.split(',')]

    if args.details:
        result = get_score_details(
            args.content,
            args.title,
            published,
            [f"img{i}" for i in range(args.images_count)],
            keywords
        )
    else:
        result = {
            "total_score": calculate_quality_score(
                args.content,
                args.title,
                published,
                [f"img{i}" for i in range(args.images_count)],
                keywords
            )
        }

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
