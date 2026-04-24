# push_qq Skill — QQ 消息推送

> ⚠️ **重要更新**: 本 skill 已重构，推荐使用 OpenClaw 内置的 `qqbot_channel_api` 工具发送 QQ 消息，而非直接调用 API。

## 触发条件

当系统需要向用户推送 QQ 消息时触发。

## OpenClaw 原生用法（推荐）

在 OpenClaw Agent 会话中，直接使用 `qqbot_channel_api` 工具：

```json
{
  "method": "POST",
  "path": "/users/{openid}/messages",
  "body": {
    "content": [{"type": "text", "data": {"text": "消息内容"}}],
    "msg_type": 0
  }
}
```

### 完整示例

```
用户请求新闻 → Master Agent 编排工作流 → Distributor Agent 发送消息
                                                      ↓
                              qqbot_channel_api(
                                method="POST",
                                path="/users/AB0705E2E9F3A8D93D89423E80CF7F4A/messages",
                                body={
                                  "content": [{"type": "text", "data": {"text": "📰 今日热点新闻..."}}],
                                  "msg_type": 0
                                }
                              )
```

## 旧版直接 API 调用（已废弃）

```python
# ❌ 不推荐：手动调用 QQ API
url = f"https://bot.q.qq.com/v2/users/{user_id}/messages"
headers = {"Authorization": f"Bot {app_id}.{token}"}
requests.post(url, headers=headers, json=payload)

# ✅ 推荐：通过 qqbot_channel_api（自动处理 Token 鉴权）
```

## 发送文本消息

```json
{
  "method": "POST",
  "path": "/users/{target_openid}/messages",
  "body": {
    "content": [{"type": "text", "data": {"text": "消息内容"}}],
    "msg_type": 0
  }
}
```

## 发送图片消息

```json
{
  "method": "POST",
  "path": "/users/{target_openid}/messages",
  "body": {
    "content": [
      {"type": "text", "data": {"text": "图片说明"}},
      {"type": "image", "data": {"file_id": "图片file_id或URL"}}
    ],
    "msg_type": 0
  }
}
```

## 发送群消息

```json
{
  "method": "POST",
  "path": "/groups/{group_openid}/messages",
  "body": {
    "content": [{"type": "text", "data": {"text": "群消息内容"}}],
    "msg_type": 0
  }
}
```

## 参数说明

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `openid` | string | 是 | 用户 OpenID，可通过消息事件获取 |
| `content` | array | 是 | 消息内容数组，支持 text 和 image 类型 |
| `msg_type` | number | 是 | 消息类型：0=文本消息 |

## 错误处理

| 错误码 | 说明 | 处理方式 |
|--------|------|----------|
| 401 | Token 鉴权失败 | 检查 OpenClaw QQ Bot 配置 |
| 11241 | 无 API 权限 | 在 QQ 开放平台申请权限 |
| 304023 | 参数错误 | 检查 openid 和 content 格式 |

## 获取用户 OpenID 的方式

1. **通过消息事件**：用户给 Bot 发消息时，OpenClaw 会携带 sender 的 openid
2. **通过 QQ 开放平台**：在机器人设置中查看
3. **通过 Webhook**：监听 `openid` 字段（注意：不是自己写 Flask 服务，而是配置 QQ 平台的 Webhook 回调地址到 OpenClaw）

## 注意事项

1. 私域 Bot 才能主动发送私信
2. 每天主动消息有数量限制
3. 消息内容需要符合 QQ 平台规范
4. 使用 `qqbot_channel_api` 时不需要手动填写 Authorization header，工具会自动处理