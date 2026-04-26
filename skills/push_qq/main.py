#!/usr/bin/env python3
"""
push_qq Skill
通过 OpenClaw QQ Bot 发送消息
"""

import subprocess
import json
import yaml
import argparse
from pathlib import Path
from typing import Dict, Any, Optional


# OpenClaw CLI 路径
OPENCLAW_CLI = "openclaw"

# QQ机器人配置路径
QQ_CONFIG_PATH = Path(__file__).parent.parent.parent / "config" / "qq_config.yaml"


def _load_qq_config() -> Dict[str, str]:
    """从配置文件加载QQ机器人配置"""
    if QQ_CONFIG_PATH.exists():
        with open(QQ_CONFIG_PATH, "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)
            return {
                "target_openid": config.get("target_user_openid", "")
            }
    return {"target_openid": ""}


def _run_openclaw(args: list) -> Dict[str, Any]:
    """运行 openclaw CLI 并返回结果"""
    try:
        result = subprocess.run(
            [OPENCLAW_CLI] + args,
            capture_output=True,
            text=True,
            timeout=30
        )
        if result.returncode == 0:
            try:
                data = json.loads(result.stdout)
                # OpenClaw 返回格式统一化
                if data.get("action") == "send" and data.get("payload", {}).get("result", {}).get("messageId"):
                    return {"success": True, "message": "消息发送成功"}
                return {"success": True, "message": result.stdout}
            except json.JSONDecodeError:
                return {"success": True, "message": result.stdout}
        else:
            return {"success": False, "message": result.stderr or f"exit {result.returncode}"}
    except subprocess.TimeoutExpired:
        return {"success": False, "message": "超时"}
    except Exception as e:
        return {"success": False, "message": str(e)}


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
    args = [
        "message", "send",
        "--channel", "qqbot",
        "--target", user_id,
        "--message", message,
        "--json"
    ]
    if image_url:
        args.extend(["--media", image_url])

    return _run_openclaw(args)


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
    args = [
        "message", "send",
        "--channel", "qqbot",
        "--target", group_openid,
        "--message", message,
        "--json"
    ]
    if image_url:
        args.extend(["--media", image_url])

    return _run_openclaw(args)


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

    return {"success": True, "message": "模拟消息发送成功"}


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
    msg = caption if caption else ""
    return send_qq_message(user_id, msg, image_url)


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
    text_content = f"{title}\n\n{content}"
    if url:
        text_content += f"\n\n链接: {url}"

    msg = text_content
    if image_url:
        return send_qq_message(user_id, msg, image_url)
    return send_qq_message(user_id, msg)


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
