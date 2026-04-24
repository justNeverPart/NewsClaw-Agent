#!/usr/bin/env python3
"""
fetch_webpage Skill
抓取网页HTML内容
"""

import requests
from typing import Dict, Any
import argparse
import json
import chardet


DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
}


def fetch_webpage(url: str, timeout: int = 10) -> Dict[str, Any]:
    """
    抓取网页内容

    Args:
        url: 网页URL
        timeout: 超时时间（秒）

    Returns:
        包含status, html, error的字典
    """
    try:
        response = requests.get(url, headers=DEFAULT_HEADERS, timeout=timeout)
        response.raise_for_status()

        # 使用chardet进行更准确的编码检测
        raw_content = response.content
        detected = chardet.detect(raw_content)
        encoding = detected.get('encoding', 'utf-8') or 'utf-8'

        # 常见的误检测修正
        if encoding.lower() in ('iso-8859-1', 'windows-1252', 'cp1252'):
            # 检查是否真的是UTF-8
            try:
                decoded = raw_content.decode('utf-8')
                encoding = 'utf-8'
            except UnicodeDecodeError:
                # 如果ISO-8859-1能正常解码但内容看起来像UTF-8，使用UTF-8
                try:
                    raw_content.decode('iso-8859-1')
                    # 检查是否有UTF-8特征
                    if any(b'\xe4' in raw_content or b'\xe5' in raw_content or b'\xe6' in raw_content for _ in range(1)):
                        encoding = 'utf-8'
                except:
                    pass

        response.encoding = encoding

        return {
            "status": "success",
            "html": response.text,
            "url": response.url,  # 可能被重定向
            "status_code": response.status_code
        }

    except requests.exceptions.Timeout:
        return {
            "status": "error",
            "html": "",
            "error": f"请求超时（{timeout}秒）"
        }

    except requests.exceptions.HTTPError as e:
        return {
            "status": "error",
            "html": "",
            "error": f"HTTP错误: {e.response.status_code}"
        }

    except requests.exceptions.RequestException as e:
        return {
            "status": "error",
            "html": "",
            "error": f"请求失败: {str(e)}"
        }


def main():
    """命令行入口"""
    parser = argparse.ArgumentParser(description='抓取网页内容')
    parser.add_argument("--url", required=True, help="网页URL")
    parser.add_argument("--timeout", type=int, default=10, help="超时时间（秒）")

    args = parser.parse_args()

    result = fetch_webpage(args.url, args.timeout)

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
