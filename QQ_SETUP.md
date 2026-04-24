# QQ 机器人消息接收配置指南

## 准备工作

### 1. 安装 ngrok

访问 https://ngrok.com/download 下载并安装：

```bash
# Linux/macOS
./ngrok authtoken <your-token>

# Windows
ngrok.exe authtoken <your-token>
```

### 2. 启动消息接收服务

```bash
conda activate rag
python scripts/qq_webhook_server.py
```

服务启动后显示：
```
==================================================
QQ 消息接收服务已启动
本地地址: http://localhost:5000
Webhook 端点: http://localhost:5000/webhook/qq
查看 OpenID: http://localhost:5000/openids
==================================================
```

### 3. 启动 ngrok 穿透

打开另一个终端：

```bash
ngrok http 5000
```

会显示类似：
```
Session Status                online
Account                      xxx@email.com
Forwarding                    https://abc123def456.ngrok-free.app -> http://localhost:5000
```

复制 `https://abc123def456.ngrok-free.app` 这个公网地址。

### 4. 配置 QQ 开放平台

1. 登录 QQ 开放平台：https://q.qq.com
2. 进入你的机器人应用设置
3. 找到「消息接收配置」或「Webhook 配置」
4. 将 Webhook URL 设置为：
   ```
   https://abc123def456.ngrok-free.app/webhook/qq
   ```
5. 保存配置

### 5. 获取用户 OpenID

1. 让目标用户给机器人发送一条消息
2. 查看消息接收服务终端，会显示发现的 OpenID：
   ```
   发现新 OpenID: U8x9A2B3C4D5E6F7...
   时间: 2024-01-01T12:00:00
   ```
3. 或者访问 http://localhost:5000/openids 查看所有发现的 OpenID

### 6. 配置目标用户

将获取到的 OpenID 填入 `config/qq_config.yaml`：

```yaml
qq_app_id: "1903886316"
qq_bot_token: "你的机器人令牌"
qq_api_base: "https://bot.q.qq.com"

target_user_openid: "U8x9A2B3C4D5E6F7..."  # 填入这里
```

## 测试完整流程

```bash
# 1. 启动消息接收服务（终端1）
conda activate rag
python scripts/qq_webhook_server.py

# 2. 启动 ngrok（终端2）
ngrok http 5000

# 3. 运行新闻推送（终端3）
conda activate rag
python scripts/run_daily_digest.py
```

## 注意事项

1. **ngrok 免费版**每次重启会换地址，需要重新配置
2. **ngrok 免费版**只能保持 2 小时连接，建议有条件使用付费版或内网穿透
3. 确保 QQ 开放平台的配置已启用「消息接收」
4. 如果消息未收到，检查 ngrok 状态是否 online

## 常见问题

Q: ngrok 显示 offline
A: 检查本地服务是否正常运行，确保端口 5000 未被占用

Q: 消息已发送但 OpenID 未发现
A: 检查 QQ 开放平台的 Webhook 配置是否正确保存

Q: 如何确认配置生效
A: 访问 http://localhost:5000/openids 查看是否有 OpenID 记录
