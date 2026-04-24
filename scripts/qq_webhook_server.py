#!/usr/bin/env python3
"""
QQ 消息接收服务
用于接收 QQ 机器人消息回调，获取用户 OpenID

启动方式:
    python scripts/qq_webhook_server.py

配合 ngrok 使用:
    1. 启动本服务: python scripts/qq_webhook_server.py
    2. 启动 ngrok: ngrok http 5000
    3. 将 ngrok 提供的公网 URL 配置到 QQ 开放平台
"""

import json
import time
import threading
from flask import Flask, request, jsonify
from datetime import datetime


app = Flask(__name__)

# 存储收到的消息
received_messages = []
# 存储用户 OpenID
discovered_openids = set()
# 存储回调验证token（如果需要）
verify_token = ""


@app.route("/", methods=["GET"])
def index():
    """首页 - 显示服务状态"""
    return jsonify({
        "status": "running",
        "service": "QQ Message Receiver",
        "uptime": time.time(),
        "received_count": len(received_messages),
        "discovered_openids": list(discovered_openids)
    })


@app.route("/webhook/qq", methods=["POST"])
def qq_webhook():
    """接收 QQ 机器人消息回调"""
    try:
        data = request.get_json()
        if data:
            received_messages.append({
                "time": datetime.now().isoformat(),
                "data": data
            })

            # 尝试提取 OpenID
            # QQ 消息回调可能的字段: user_openid, openid, user_id, fromUin
            openid = None
            for key in ["user_openid", "openid", "user_id", "fromUin", "user_id"]:
                if key in data:
                    openid = data[key]
                    break

            # 从嵌套结构中查找
            if not openid:
                if "user" in data:
                    openid = data["user"].get("openid") or data["user"].get("user_id")
                elif "message" in data:
                    openid = data["message"].get("openid")

            if openid:
                discovered_openids.add(openid)
                print(f"\n{'='*50}")
                print(f"发现新 OpenID: {openid}")
                print(f"时间: {datetime.now().isoformat()}")
                print(f"消息内容: {json.dumps(data, ensure_ascii=False)[:200]}")
                print(f"{'='*50}\n")

            return jsonify({"ret": 0, "msg": "ok"})
        else:
            return jsonify({"ret": 1, "msg": "no data"})

    except Exception as e:
        print(f"处理消息异常: {e}")
        return jsonify({"ret": 1, "msg": str(e)})


@app.route("/messages", methods=["GET"])
def get_messages():
    """获取已接收的消息"""
    return jsonify({
        "count": len(received_messages),
        "messages": received_messages[-50:]  # 返回最近50条
    })


@app.route("/openids", methods=["GET"])
def get_openids():
    """获取已发现的 OpenID"""
    return jsonify({
        "count": len(discovered_openids),
        "openids": list(discovered_openids)
    })


@app.route("/clear", methods=["POST"])
def clear_data():
    """清除已存储的数据"""
    received_messages.clear()
    discovered_openids.clear()
    return jsonify({"status": "cleared"})


def start_flask(port=5000):
    """启动 Flask 服务"""
    print(f"\n{'='*50}")
    print("QQ 消息接收服务已启动")
    print(f"本地地址: http://localhost:{port}")
    print(f"Webhook 端点: http://localhost:{port}/webhook/qq")
    print(f"查看 OpenID: http://localhost:{port}/openids")
    print(f"{'='*50}")
    print("\n等待接收消息...\n")

    app.run(host="0.0.0.0", port=port, debug=False, threaded=True)


if __name__ == "__main__":
    import sys

    port = int(sys.argv[1]) if len(sys.argv) > 1 else 5000
    start_flask(port)
