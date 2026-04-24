#!/usr/bin/env python3
"""
push_qq Skill
通过QQ渠道推送消息
"""

import os
import json
import yaml
import argparse
from pathlib import Path
from typing import Optional, Dict, Any


# QQ机器人配置路径
QQ_CONFIG_PATH = Path(__file__).parent.parent.parent / "config" / "qq_config.yaml"


def _load_qq_config() -> Dict[str, str]:
    """从配置文件加载QQ机器人配置"""
    if QQ_CONFIG_PATH.exists():
        with open(QQ_CONFIG_PATH, "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)
            return {
                "app_id": config.get("qq_app_id", ""),
                "bot_token": config.get("qq_bot_token", ""),
                "api_base": config.get("qq_api_base", "https://bot.q.qq.com"),
                "target_openid": config.get("target_user_openid", "")
            }
    return {
        "app_id": os.environ.get("QQ_APP_ID", ""),
        "bot_token": os.environ.get("QQ_BOT_TOKEN", ""),
        "api_base": "https://bot.q.qq.com",
        "target_openid": ""
    }


# 加载配置
_qq_config = _load_qq_config()
QQ_APP_ID = _qq_config["app_id"]
QQ_BOT_TOKEN = _qq_config["bot_token"]
QQ_API_BASE = _qq_config["api_base"]
TARGET_USER_OPENID = _qq_config["target_openid"]


def send_qq_message(
    user_id: str,
    message: str,
    image_url: str = None
) -> Dict[str, Any]:
    """
    发送QQ消息（单聊）

    Args:
        user_id: 用户OpenID
        message: 消息内容
        image_url: 图片URL（可选）

    Returns:
        {"success": bool, "message": str}
    """
    try:
        import requests

        url = f"{QQ_API_BASE}/v2/users/{user_id}/messages"

        headers = {
            "Authorization": f"Bot {QQ_APP_ID}.{QQ_BOT_TOKEN}",
            "Content-Type": "application/json"
        }

        # 构建消息内容
        content = [{"type": "text", "data": {"text": message}}]

        # 如果有图片，添加图片
        if image_url:
            content.append({"type": "image", "data": {"file_id": image_url}})

        payload = {
            "content": content,
            "msg_type": 0  # 0 = text message
        }

        resp = requests.post(url, headers=headers, json=payload, timeout=10)

        # 检查是否返回JSON
        content_type = resp.headers.get("Content-Type", "")
        if "json" in content_type.lower():
            result = resp.json()
            if resp.status_code == 200:
                return {
                    "success": True,
                    "message": "消息发送成功"
                }
            else:
                return {
                    "success": False,
                    "message": f"发送失败: {result.get('errmsg', result)}"
                }
        else:
            # 返回HTML说明API调用失败
            return {
                "success": False,
                "message": f"API返回错误: HTTP {resp.status_code}, 请检查Bot令牌和OpenID是否正确"
            }

    except Exception as e:
        return {
            "success": False,
            "message": f"发送异常: {str(e)}"
        }


def send_group_message(
    group_openid: str,
    message: str,
    image_url: str = None
) -> Dict[str, Any]:
    """
    发送QQ群消息

    Args:
        group_openid: 群OpenID
        message: 消息内容
        image_url: 图片URL（可选）

    Returns:
        {"success": bool, "message": str}
    """
    try:
        import requests

        url = f"{QQ_API_BASE}/v2/groups/{group_openid}/messages"

        headers = {
            "Authorization": f"Bot {QQ_APP_ID}.{QQ_BOT_TOKEN}",
            "Content-Type": "application/json"
        }

        # 构建消息内容
        content = [{"type": "text", "data": {"text": message}}]

        payload = {
            "content": content,
            "msg_type": 0
        }

        resp = requests.post(url, headers=headers, json=payload, timeout=10)

        content_type = resp.headers.get("Content-Type", "")
        if "json" in content_type.lower():
            result = resp.json()
            if resp.status_code == 200:
                return {
                    "success": True,
                    "message": "群消息发送成功"
                }
            else:
                return {
                    "success": False,
                    "message": f"发送失败: {result.get('errmsg', result)}"
                }
        else:
            return {
                "success": False,
                "message": f"API返回错误: HTTP {resp.status_code}"
            }

    except Exception as e:
        return {
            "success": False,
            "message": f"发送异常: {str(e)}"
        }


def _send_mock_message(
    user_id: str,
    message: str,
    image_url: str = None
) -> Dict[str, Any]:
    """
    模拟发送消息（用于测试）

    Args:
        user_id: 用户OpenID
        message: 消息内容
        image_url: 图片URL

    Returns:
        {"success": bool, "message": str}
    """
    print(f"\n{'=' * 50}")
    print(f"[模拟QQ消息] 发送给用户: {user_id}")
    print(f"{'=' * 50}")
    print(message)
    if image_url:
        print(f"\n[图片]: {image_url}")
    print(f"{'=' * 50}\n")

    return {
        "success": True,
        "message": "模拟消息发送成功"
    }


def send_qq_image(
    user_id: str,
    image_url: str,
    caption: str = ""
) -> Dict[str, Any]:
    """
    发送QQ图片消息

    Args:
        user_id: 用户OpenID
        image_url: 图片URL
        caption: 图片说明

    Returns:
        {"success": bool, "message": str}
    """
    try:
        import requests

        url = f"{QQ_API_BASE}/v2/users/{user_id}/messages"

        headers = {
            "Authorization": f"Bot {QQ_APP_ID}.{QQ_BOT_TOKEN}",
            "Content-Type": "application/json"
        }

        # 构建图片消息
        content = [{"type": "image", "data": {"file_id": image_url}}]
        if caption:
            content.insert(0, {"type": "text", "data": {"text": caption}})

        payload = {
            "content": content,
            "msg_type": 0
        }

        resp = requests.post(url, headers=headers, json=payload, timeout=10)

        content_type = resp.headers.get("Content-Type", "")
        if "json" in content_type.lower():
            result = resp.json()
            if resp.status_code == 200:
                return {
                    "success": True,
                    "message": "图片发送成功"
                }
            else:
                return {
                    "success": False,
                    "message": f"发送失败: {result.get('errmsg', result)}"
                }
        else:
            return {
                "success": False,
                "message": f"API返回错误: HTTP {resp.status_code}"
            }

    except Exception as e:
        return {
            "success": False,
            "message": f"图片发送异常: {str(e)}"
        }


def send_qq_card(
    user_id: str,
    title: str,
    content: str,
    url: str = None,
    image_url: str = None
) -> Dict[str, Any]:
    """
    发送QQ链接卡片消息

    Args:
        user_id: 用户OpenID
        title: 卡片标题
        content: 卡片内容
        url: 链接URL
        image_url: 图片URL

    Returns:
        {"success": bool, "message": str}
    """
    try:
        import requests

        url = f"{QQ_API_BASE}/v2/users/{user_id}/messages"

        headers = {
            "Authorization": f"Bot {QQ_APP_ID}.{QQ_BOT_TOKEN}",
            "Content-Type": "application/json"
        }

        # 构建文本内容
        text_content = f"{title}\n\n{content}"
        if url:
            text_content += f"\n\n链接: {url}"

        payload = {
            "content": [{"type": "text", "data": {"text": text_content}}],
            "msg_type": 0
        }

        resp = requests.post(url, headers=headers, json=payload, timeout=10)

        content_type = resp.headers.get("Content-Type", "")
        if "json" in content_type.lower():
            result = resp.json()
            if resp.status_code == 200:
                return {
                    "success": True,
                    "message": "卡片发送成功"
                }
            else:
                return {
                    "success": False,
                    "message": f"发送失败: {result.get('errmsg', result)}"
                }
        else:
            return {
                "success": False,
                "message": f"API返回错误: HTTP {resp.status_code}"
            }

    except Exception as e:
        return {
            "success": False,
            "message": f"卡片发送异常: {str(e)}"
        }


def main():
    """命令行入口"""
    parser = argparse.ArgumentParser(description='发送QQ消息')
    parser.add_argument("--user_id", required=True, help="用户OpenID")
    parser.add_argument("--message", required=True, help="消息内容")
    parser.add_argument("--image_url", help="图片URL（可选）")
    parser.add_argument("--test", action="store_true", help="测试模式（仅模拟）")

    args = parser.parse_args()

    if args.test:
        result = _send_mock_message(args.user_id, args.message, args.image_url)
    else:
        result = send_qq_message(args.user_id, args.message, args.image_url)

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
