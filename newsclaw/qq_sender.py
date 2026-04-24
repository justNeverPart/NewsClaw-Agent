"""
QQ 消息发送模块
集成 OpenClaw 的 qqbot_channel_api 工具

使用方式：
1. 在 OpenClaw Agent 会话中：通过 qqbot_channel_api tool 直接发送
2. 在独立 Python 脚本中：通过 OpenClaw CLI 或 REST API 发送
"""

import json
import subprocess
from typing import Dict, Any, Optional
from pathlib import Path


# OpenClaw 配置
OPENCLAW_CLI = "openclaw"  # openclaw CLI 路径


def send_via_openclaw_cli(
    openid: str,
    message: str,
    image_url: Optional[str] = None
) -> Dict[str, Any]:
    """
    通过 OpenClaw CLI 发送 QQ 消息
    
    Args:
        openid: 用户 OpenID
        message: 消息内容
        image_url: 可选的图片 URL
        
    Returns:
        发送结果
    """
    try:
        # 构建消息 JSON
        content = [{"type": "text", "data": {"text": message}}]
        
        # 如果有图片
        if image_url:
            content.append({"type": "image", "data": {"file_id": image_url}})
        
        payload = {
            "content": content,
            "msg_type": 0
        }
        
        # 使用 openclaw qq send 命令（如果存在这样的命令）
        # 或者通过 openclaw config 读取配置后发送
        
        # 临时方案：通过 REST API 调用
        # 需要先获取 gateway 配置
        result = subprocess.run(
            ["openclaw", "config", "get", "gateway.auth.token"],
            capture_output=True,
            text=True,
            timeout=5
        )
        
        if result.returncode == 0:
            token = result.stdout.strip()
            
            # 通过 curl 调用 OpenClaw 的 API
            import requests
            
            # 获取 gateway 端口
            port_result = subprocess.run(
                ["openclaw", "config", "get", "gateway.port"],
                capture_output=True,
                text=True,
                timeout=5
            )
            port = port_result.stdout.strip() if port_result.returncode == 0 else "18789"
            
            api_url = f"http://127.0.0.1:{port}/api/v1/qq/send"
            
            response = requests.post(
                api_url,
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json"
                },
                json={
                    "openid": openid,
                    "message": message,
                    "image_url": image_url
                },
                timeout=10
            )
            
            if response.status_code == 200:
                return {"success": True, "message": "发送成功"}
            else:
                return {"success": False, "message": f"API错误: {response.status_code}"}
        else:
            return {"success": False, "message": "无法获取认证token"}
            
    except Exception as e:
        return {"success": False, "message": f"发送异常: {str(e)}"}


def build_news_message(news_item: Dict, summary: Dict, news_id_short: str) -> str:
    """
    构建新闻推送消息
    
    Args:
        news_item: 新闻数据
        summary: 摘要数据
        news_id_short: 新闻ID后6位
        
    Returns:
        格式化的消息字符串
    """
    category = news_item.get("categories", ["综合"])[0]
    time_ago = news_item.get("time_ago", "")
    quality_stars = news_item.get("quality_stars", "★★★☆☆")
    source = summary.get("source_citation", "未知来源")
    
    return f"""📰 [{category}] {summary.get('title_summary', '无标题')}

{summary.get('brief_summary', '无摘要')}

🔗 来源: {source}
🕐 {time_ago}
📊 质量: {quality_stars}

回复「详情{news_id_short}」查看完整"""


def send_to_user(
    user_openid: str,
    message: str,
    use_openclaw_tool: bool = True
) -> Dict[str, Any]:
    """
    发送消息给用户
    
    Args:
        user_openid: 用户 OpenID
        message: 消息内容
        use_openclaw_tool: 是否使用 OpenClaw tool（推荐）
        
    Returns:
        发送结果
    """
    if use_openclaw_tool:
        # 推荐方式：在 OpenClaw Agent 会话中通过 tool_calls 使用
        # 外部脚本无法直接调用 tool，需要通过 CLI
        return send_via_openclaw_cli(user_openid, message)
    else:
        # 旧方式：直接调用 QQ API（不推荐）
        from skills.push_qq.main import send_qq_message
        return send_qq_message(user_openid, message)


def notify_scheduler_complete(task_name: str, result: Dict[str, Any]) -> None:
    """
    通知调度任务完成
    
    通过 OpenClaw system event 机制通知
    """
    try:
        import subprocess
        result_json = json.dumps(result, ensure_ascii=False)
        subprocess.run(
            ["openclaw", "system", "event", 
             "--text", f"Task {task_name} completed: {result_json}",
             "--mode", "now"],
            capture_output=True,
            timeout=5
        )
    except Exception:
        pass  # 忽略通知失败