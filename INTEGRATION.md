# NewsClaw Agent - OpenClaw 集成指南

本文档说明如何正确地将 NewsClaw Agent 项目与 OpenClaw 框架集成。

---

## 一、核心问题与解决方案

### 问题 1：Agent 不是真正的 OpenClaw Agent

**现状**：项目中的 `MasterAgent` 等只是 Python 类，通过 import 调用。

**解决**：使用 OpenClaw 的 `sessions_spawn` 启动真正的 Agent 会话。

### 问题 2：重复实现 QQ API

**现状**：`skills/push_qq/main.py` 手动调用 QQ API。

**解决**：使用 OpenClaw 内置的 `qqbot_channel_api` 工具。

### 问题 3：Webhook 服务多余

**现状**：项目自己写了 Flask 服务接收 QQ 消息。

**解决**：OpenClaw 的 QQ Bot 插件已经处理消息接收和路由。

---

## 二、正确的集成架构

```
┌─────────────────────────────────────────────────────────────┐
│                    OpenClaw Gateway                          │
│                                                              │
│  ┌──────────────┐      ┌──────────────────────────────────┐ │
│  │ QQ Bot 插件  │ ───► │  QQ 消息路由到 Agent 会话          │ │
│  └──────────────┘      └──────────────────────────────────┘ │
│                                                              │
│  ┌──────────────────────────────────────────────────────────┐│
│  │ Master Agent (newsclaw-master)                           ││
│  │  - 解析用户意图                                           ││
│  │  - 通过 sessions_spawn 调度子 Agent                       ││
│  │  - 使用 qqbot_channel_api 发送消息                        ││
│  └──────────────────────────────────────────────────────────┘│
│                                                              │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐            │
│  │ Collector   │ │ Parser      │ │ Filter      │  ...       │
│  │ Agent       │ │ Agent       │ │ Agent       │            │
│  │ (子会话)    │ │ (子会话)    │ │ (子会话)    │            │
│  └─────────────┘ └─────────────┘ └─────────────┘            │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

---

## 三、实现方式

### 3.1 Master Agent 作为 OpenClaw Agent

```python
# newsclaw/master_agent.py

SYSTEM_PROMPT = """
你是 NewsClaw 新闻推送系统的 Master Agent。

工作方式：
1. 通过 sessions_spawn 启动子 Agent（collector, parser, filter, summarizer）
2. 通过 qqbot_channel_api 工具发送 QQ 消息
3. 使用 TaskFlow 编排工作流程

命令：
- "新闻" → 触发采集→解析→筛选→摘要→推送流程
- "帮助" → 显示帮助
"""

# 在 OpenClaw 中，Agent 通过 system prompt 定义
# 不需要手动写 handle_message，OpenClaw 会自动路由消息
```

### 3.2 使用 sessions_spawn 调度子 Agent

```python
# 在 Master Agent 中启动子 Agent
from openclaw import sessions_spawn

# 启动 Collector Agent
collector_session = await sessions_spawn(
    agentId="newsclaw-collector",
    mode="run",
    task="采集 AI 和体育分类的新闻"
)

# 收集结果
collector_result = await collector_session.result()

# 启动 Parser Agent
parser_session = await sessions_spawn(
    agentId="newsclaw-parser", 
    mode="run", 
    task=f"解析以下新闻: {collector_result}"
)
```

### 3.3 使用 qqbot_channel_api 发送消息

```python
# 在 Agent 会话中，调用 qqbot_channel_api 工具
{
    "tool": "qqbot_channel_api",
    "params": {
        "method": "POST",
        "path": "/users/AB0705E2E9F3A8D93D89423E80CF7F4A/messages",
        "body": {
            "content": [{"type": "text", "data": {"text": "📰 今日热点新闻..."}}],
            "msg_type": 0
        }
    }
}
```

---

## 四、项目目录重构

```
NewsClaw-Agent/
├── README.md
├── INTEGRATION.md              # ← 新增：本集成指南
├── config/
│   ├── openclaw.json           # OpenClaw 配置
│   ├── news_sources.yaml
│   ├── user_preferences.yaml
│   └── qq_config.yaml           # 已更新为支持环境变量
├── agents/                      # Agent 定义（OpenClaw sessions）
│   ├── master/
│   │   ├── AGENTS.md          # Agent 工作规范
│   │   └── SOUL.md            # Agent 人格
│   ├── collector/
│   ├── parser/
│   ├── filter/
│   ├── summarizer/
│   └── distributor/
├── skills/                      # Skill 工具（OpenClaw native）
│   ├── fetch_rss/
│   ├── fetch_webpage/
│   ├── parse_html/
│   ├── score_quality/
│   ├── generate_summary/
│   ├── push_qq/                # 已更新：推荐使用 qqbot_channel_api
│   └── news_digest/           # 新增：主工作流 skill
├── newsclaw/                   # 新增：OpenClaw 集成层
│   ├── __init__.py
│   ├── config.yaml
│   ├── master_agent.py        # 主 Agent 实现
│   ├── qq_sender.py           # QQ 发送辅助
│   └── ...
├── scripts/                    # 辅助脚本
├── tests/
└── data/
```

---

## 五、消息流向

### 5.1 用户发送"新闻"命令

```
用户 (QQ) 
    │
    ▼
OpenClaw Gateway (QQ Bot 插件)
    │  消息事件包含: sender.openid, message.content
    ▼
Master Agent (newsclaw-master 会话)
    │
    ├─► sessions_spawn: Collector Agent
    │       │
    │       ▼ 返回: raw_items
    │
    ├─► sessions_spawn: Parser Agent
    │       │ 输入: raw_items
    │       ▼ 返回: parsed_news
    │
    ├─► sessions_spawn: Filter Agent
    │       │ 输入: parsed_news
    │       ▼ 返回: filtered_news
    │
    ├─► sessions_spawn: Summarizer Agent
    │       │ 输入: filtered_news
    │       ▼ 返回: summaries
    │
    └─► qqbot_channel_api (发送消息给用户)
            │ openid: 从消息事件获取
            │ message: 构建好的新闻摘要
            ▼
用户 (QQ)
```

### 5.2 定时任务触发

```
OpenClaw Cron
    │
    ▼
Master Agent (newsclaw-master 会话)
    │
    ▼ (同上流程)
qqbot_channel_api → 用户 (QQ)
```

---

## 六、关键配置

### 6.1 OpenClaw 配置 (config/openclaw.json)

```json
{
  "agents": {
    "newsclaw-master": {
      "systemPrompt": "你是 NewsClaw 新闻推送系统的 Master Agent..."
    },
    "newsclaw-collector": {...},
    "newsclaw-parser": {...}
  },
  "channels": {
    "qqbot": {
      "enabled": true,
      "appId": "${QQ_APP_ID}",
      "clientSecret": "${QQ_BOT_TOKEN}"
    }
  },
  "scheduler": {
    "jobs": [
      {"name": "morning_digest", "cron": "0 8 * * *", "task": "news"},
      {"name": "noon_digest", "cron": "0 12 * * *", "task": "news"},
      {"name": "evening_digest", "cron": "0 18 * * *", "task": "news"}
    ]
  }
}
```

### 6.2 QQ Bot 配置 (qq_config.yaml)

```yaml
# 使用环境变量，不要硬编码敏感信息
qq_app_id: ${QQ_APP_ID:""}
qq_bot_token: ${QQ_BOT_TOKEN:""}
target_user_openid: ${TARGET_USER_OPENID:""}
```

---

## 七、常见问题

### Q1: 如何获取用户的 OpenID？

当用户给 Bot 发消息时，OpenClaw 的 QQ 插件会在消息事件中包含 `sender.openid`。Master Agent 可以从消息上下文中获取。

### Q2: 为什么 push_qq/main.py 有两个版本？

已经更新为推荐使用 `qqbot_channel_api`。旧的直接调用 API 方式保留在 `main.py` 中作为备用。

### Q3: Webhook 服务还需要吗？

不需要。OpenClaw 的 QQ Bot 插件已经处理消息接收。不要自己写 Flask 服务来接收 QQ 消息。

### Q4: 如何测试？

```bash
# 手动触发每日摘要
python scripts/run_daily_digest.py

# 查看 OpenClaw 状态
openclaw status

# 查看 QQ Bot 连接
openclaw status --deep
```

---

## 八、下一步

1. 将 `agents/` 目录下的 Python 类转换为真正的 OpenClaw Agent 定义
2. 使用 `sessions_spawn` 替代直接的 Python import 调用
3. 配置 OpenClaw cron 任务替代自定义 scheduler.py
4. 删除 `scripts/qq_webhook_server.py`（不再需要）
5. 清理 `skills/push_qq/main.py` 中的直接 API 调用

---

**注意**：本项目目前处于过渡阶段，`agents/` 目录下的实现仍可作为独立 Python 模块运行，但与 OpenClaw 的真正集成需要按照本文档的指导进行重构。