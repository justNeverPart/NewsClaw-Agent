#!/usr/bin/env python3
"""
generate_summary Skill
生成新闻摘要
"""

from typing import List, Dict, Any, Optional
import re
import argparse
import json


def generate_all_summaries(
    content: str,
    title: str = "",
    source: str = "",
    title_length: int = 40,
    brief_length: int = 120,
    detail_length: int = 400
) -> Dict[str, Any]:
    """
    生成多种规格的摘要

    Args:
        content: 文章正文
        title: 文章标题
        source: 来源名称
        title_length: 标题摘要长度
        brief_length: 要点摘要长度
        detail_length: 详细摘要长度

    Returns:
        {
            "title_summary": "...",     # 标题级摘要
            "brief_summary": "...",     # 要点摘要
            "detail_summary": "...",    # 详细摘要
            "qa_pairs": [{"Q": "...", "A": "..."}]
        }
    """
    # 提取关键句子
    key_sentences = extract_key_sentences(content)

    # 生成各规格摘要
    title_summary = generate_title_summary(title, title_length)
    brief_summary = generate_brief_summary_from_sentences(key_sentences, brief_length)
    detail_summary = generate_detail_summary_from_sentences(key_sentences, detail_length)

    # 生成问答对
    qa_pairs = generate_qa_pairs(content, title)

    return {
        "title_summary": title_summary,
        "brief_summary": brief_summary,
        "detail_summary": detail_summary,
        "qa_pairs": qa_pairs,
        "source": source
    }


def extract_key_sentences(content: str, max_sentences: int = 5) -> List[str]:
    """
    提取关键句子

    Args:
        content: 文章正文
        max_sentences: 最大句子数

    Returns:
        关键句子列表
    """
    if not content:
        return []

    # 按句子分割
    sentences = re.split(r'[.。!！?？\n]', content)
    sentences = [s.strip() for s in sentences if len(s.strip()) > 10]

    if not sentences:
        return []

    # 简单评分：包含数字、专有名词的句子优先
    scored = []
    for s in sentences:
        score = 0

        # 包含数字（可能包含具体数据）
        if re.search(r'\d+', s):
            score += 2

        # 包含年份/日期
        if re.search(r'20\d{2}|去年|今年|昨日|今日|本周|本月', s):
            score += 2

        # 包含百分比
        if re.search(r'\d+%|百分之', s):
            score += 1

        # 长度适中（不太短也不太长）
        if 15 <= len(s) <= 60:
            score += 1

        # 开头句子优先（通常包含核心信息）
        if sentences.index(s) < 3:
            score += 0.5

        scored.append((score, s))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [s for _, s in scored[:max_sentences]]


def generate_title_summary(title: str, max_length: int = 15) -> str:
    """
    生成标题级摘要（精简标题）

    Args:
        title: 原始标题
        max_length: 最大长度

    Returns:
        精简后的标题
    """
    if not title:
        return ""

    # 去除括号内容
    clean_title = re.sub(r'[（(【\[].*?[]}】）)]', '', title)

    # 去除常见前缀
    prefixes = ['突发：', '快讯：', '最新：', '刚刚：', '重磅：', '【今日头条】', '[热点]']
    for prefix in prefixes:
        if clean_title.startswith(prefix):
            clean_title = clean_title[len(prefix):]

    if len(clean_title) <= max_length:
        return clean_title

    # 截取前半部分
    return clean_title[:max_length] + "..."


def generate_brief_summary(content: str, max_length: int = 50) -> str:
    """
    生成要点摘要

    Args:
        content: 文章正文
        max_length: 最大长度

    Returns:
        要点摘要
    """
    key_sentences = extract_key_sentences(content, 2)

    if not key_sentences:
        # 回退：取开头
        brief = content[:max_length * 2]
    else:
        brief = "。".join(key_sentences)

    # 截断
    if len(brief) > max_length:
        brief = brief[:max_length] + "..."

    return brief


def generate_brief_summary_from_sentences(
    sentences: List[str],
    max_length: int = 50
) -> str:
    """从关键句子生成要点摘要"""
    if not sentences:
        return ""

    brief = "。".join(sentences[:2])  # 取前两句

    if len(brief) > max_length:
        brief = brief[:max_length] + "..."

    return brief


def generate_detail_summary(content: str, max_length: int = 200) -> str:
    """
    生成详细摘要

    Args:
        content: 文章正文
        max_length: 最大长度

    Returns:
        详细摘要
    """
    key_sentences = extract_key_sentences(content, 5)

    if not key_sentences:
        # 回退：取开头
        detail = content[:max_length * 2]
    else:
        detail = "。".join(key_sentences)

    # 截断
    if len(detail) > max_length:
        detail = detail[:max_length] + "..."

    return detail


def generate_detail_summary_from_sentences(
    sentences: List[str],
    max_length: int = 200
) -> str:
    """从关键句子生成详细摘要"""
    if not sentences:
        return ""

    detail = "。".join(sentences[:5])

    if len(detail) > max_length:
        detail = detail[:max_length] + "..."

    return detail


def generate_qa_pairs(
    content: str,
    title: str = "",
    num_pairs: int = 3
) -> List[Dict[str, str]]:
    """
    生成关键问答对

    Args:
        content: 文章正文
        title: 文章标题
        num_pairs: 生成数量

    Returns:
        [{"Q": "...", "A": "..."}]
    """
    qa_pairs = []

    key_sentences = extract_key_sentences(content, 3)

    # 是什么/关于什么
    if title:
        clean_title = generate_title_summary(title, 50)
        qa_pairs.append({
            "Q": "这条新闻关于什么？",
            "A": clean_title
        })

    # 主要内容是什么
    if key_sentences:
        qa_pairs.append({
            "Q": "主要内容是什么？",
            "A": key_sentences[0][:80]
        })

    # 重要细节
    if len(key_sentences) > 1:
        qa_pairs.append({
            "Q": "还有什么重要信息？",
            "A": key_sentences[1][:80]
        })

    return qa_pairs[:num_pairs]


def generate_5w1h(content: str) -> Dict[str, str]:
    """
    提取5W1H关键信息

    Args:
        content: 文章正文

    Returns:
        {"what": "", "who": "", "when": "", "where": "", "why": "", "how": ""}
    """
    result = {
        "what": "",
        "who": "",
        "when": "",
        "where": "",
        "why": "",
        "how": ""
    }

    if not content:
        return result

    # 简单模式匹配
    sentences = extract_key_sentences(content, 10)

    for sentence in sentences:
        # When - 时间
        if not result["when"]:
            time_patterns = [
                r'(20\d{2})年(\d{1,2})月(\d{1,2})日',
                r'(\d{1,2})月(\d{1,2})日',
                r'昨日|今日|明日|前日',
                r'(\d+)年(前|后)'
            ]
            for pattern in time_patterns:
                match = re.search(pattern, sentence)
                if match:
                    result["when"] = match.group(0)
                    break

        # Where - 地点
        if not result["where"]:
            # 常见地点模式
            location_patterns = [
                r'在([^，,。!！?？]{2,10})[说做发表示指出称]',
                r'来自([^，,。!！?！]{2,10})的',
                r'([^\s]{2,10})(国|省|市|区|县)'
            ]
            for pattern in location_patterns:
                match = re.search(pattern, sentence)
                if match:
                    result["where"] = match.group(1) + match.group(2) if len(match.groups()) > 1 else match.group(1)
                    break

    return result


def main():
    """命令行入口"""
    parser = argparse.ArgumentParser(description='生成新闻摘要')
    parser.add_argument("--content", required=True, help="文章正文")
    parser.add_argument("--title", default="", help="文章标题")
    parser.add_argument("--source", default="", help="来源名称")
    parser.add_argument("--title_length", type=int, default=15, help="标题摘要长度")
    parser.add_argument("--brief_length", type=int, default=50, help="要点摘要长度")
    parser.add_argument("--detail_length", type=int, default=200, help="详细摘要长度")

    args = parser.parse_args()

    result = generate_all_summaries(
        args.content,
        args.title,
        args.source,
        args.title_length,
        args.brief_length,
        args.detail_length
    )

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
