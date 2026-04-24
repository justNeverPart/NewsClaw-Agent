#!/usr/bin/env python3
"""
parse_html Skill
从网页HTML中提取正文内容和元数据
"""

import requests
from bs4 import BeautifulSoup
from typing import Dict, Any, List, Optional
import re
from urllib.parse import urljoin
import argparse
import json


# 默认请求头
DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
}


def extract_content(url: str = None, html: str = None, language_hint: str = None) -> Dict[str, Any]:
    """
    提取网页内容和元数据

    Args:
        url: 网页URL（可选，如果不提供html则自动获取）
        html: HTML内容（可选）
        language_hint: 语言提示

    Returns:
        包含content, summary, author, images等字段的字典
    """
    # 如果没有HTML内容，先获取
    if not html and url:
        html = _fetch_html(url)
    elif not html:
        return {}

    if not html:
        return {}

    soup = BeautifulSoup(html, "html.parser")

    # 移除script和style标签
    for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
        tag.decompose()

    # 提取元数据
    result = {
        "title": _extract_title(soup),
        "author": _extract_author(soup),
        "published": _extract_date(soup),
        "images": _extract_images(soup, url or ""),
        "content": _extract_article_content(soup),
        "language": _detect_language(soup.get_text() or "", language_hint),
        "summary": ""
    }

    # 生成摘要
    if result["content"]:
        result["summary"] = _generate_summary(result["content"])

    return result


def _fetch_html(url: str) -> str:
    """获取网页HTML"""
    try:
        import chardet
        response = requests.get(url, headers=DEFAULT_HEADERS, timeout=10)
        # 使用chardet进行更准确的编码检测
        raw_content = response.content
        detected = chardet.detect(raw_content)
        encoding = detected.get('encoding', 'utf-8') or 'utf-8'

        # 常见的误检测修正
        if encoding.lower() in ('iso-8859-1', 'windows-1252', 'cp1252'):
            try:
                raw_content.decode('utf-8')
                encoding = 'utf-8'
            except UnicodeDecodeError:
                pass

        response.encoding = encoding
        return response.text
    except Exception as e:
        print(f"Fetch error: {e}")
        return ""


def _extract_title(soup: BeautifulSoup) -> str:
    """提取标题"""
    # 优先og:title
    og_title = soup.find("meta", {"property": "og:title"})
    if og_title:
        return og_title.get("content", "")

    # 次选title标签
    if soup.title:
        return soup.title.string or ""

    # 再选h1
    h1 = soup.find("h1")
    if h1:
        return h1.get_text(strip=True)

    return ""


def _extract_author(soup: BeautifulSoup) -> Optional[str]:
    """提取作者"""
    # meta标签 - name="author"
    author = soup.find("meta", {"name": "author"})
    if author:
        return author.get("content")

    # og标签
    author = soup.find("meta", {"property": "og:article:author"})
    if author:
        return author.get("content")

    # schema.org
    author_elem = soup.find(attrs={"itemprop": "author"})
    if author_elem:
        return author_elem.get_text(strip=True)

    # 常见class
    for class_name in ["author", "byline", "writer"]:
        elem = soup.find(class_=re.compile(class_name, re.I))
        if elem:
            return elem.get_text(strip=True)

    return None


def _extract_date(soup: BeautifulSoup) -> Optional[str]:
    """提取发布日期"""
    # og:article:published_time
    date = soup.find("meta", {"property": "og:article:published_time"})
    if date:
        return date.get("content")

    # article:published_time
    date = soup.find("meta", {"property": "article:published_time"})
    if date:
        return date.get("content")

    # time标签
    time_elem = soup.find("time")
    if time_elem:
        return time_elem.get("datetime") or time_elem.get_text(strip=True)

    return None


def _extract_images(soup: BeautifulSoup, base_url: str) -> List[str]:
    """提取图片URL"""
    images = []
    seen = set()  # 去重

    for img in soup.find_all("img"):
        src = img.get("src") or img.get("data-src") or img.get("lazy-src")
        if src and src not in seen:
            # 跳过图标和小图
            if any(skip in src.lower() for skip in ['icon', 'logo', 'avatar', 'button']):
                continue

            # 处理相对URL
            full_url = urljoin(base_url, src)
            seen.add(full_url)
            images.append(full_url)

    return images[:10]  # 最多10张图片


def _extract_article_content(soup: BeautifulSoup) -> str:
    """提取文章正文"""
    # 尝试常见文章容器

    # 1. article标签
    article = soup.find("article")
    if article:
        text = article.get_text(separator="\n", strip=True)
        if len(text) > 100:
            return text

    # 2. main标签
    main = soup.find("main")
    if main:
        text = main.get_text(separator="\n", strip=True)
        if len(text) > 100:
            return text

    # 3. class包含content/article/post/entry的div
    for class_name in ["content", "article", "post", "entry", "story", "text"]:
        elem = soup.find(class_=re.compile(class_name, re.I))
        if elem:
            text = elem.get_text(separator="\n", strip=True)
            if len(text) > 100:
                return text

    # 4. id包含content/article/post的div
    for id_name in ["content", "article", "post", "story", "main-text"]:
        elem = soup.find(id=re.compile(id_name, re.I))
        if elem:
            text = elem.get_text(separator="\n", strip=True)
            if len(text) > 100:
                return text

    # 5. 回退到body
    body = soup.find("body")
    if body:
        return body.get_text(separator="\n", strip=True)

    return ""


def _detect_language(text: str, hint: str = None) -> str:
    """检测语言"""
    if hint:
        return hint

    if not text:
        return "en"

    # 统计中文字符
    chinese_chars = sum(1 for c in text if '\u4e00' <= c <= '\u9fff')
    total_chars = len(text)

    if total_chars == 0:
        return "en"

    chinese_ratio = chinese_chars / total_chars
    return "zh" if chinese_ratio > 0.3 else "en"


def _generate_summary(content: str, max_length: int = 200) -> str:
    """生成简短摘要"""
    # 清理空白字符
    lines = [line.strip() for line in content.split('\n') if line.strip()]
    summary = ' '.join(lines)

    if len(summary) > max_length:
        summary = summary[:max_length] + '...'

    return summary


def main():
    """命令行入口"""
    parser = argparse.ArgumentParser(description='解析HTML内容')
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--url", help="网页URL")
    group.add_argument("--html", help="HTML内容字符串")
    parser.add_argument("--language_hint", choices=["zh", "en"], help="语言提示")

    args = parser.parse_args()

    result = extract_content(args.url, args.html, args.language_hint)

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
