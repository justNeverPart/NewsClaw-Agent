# NewsClaw Skill - 定时新闻摘要推送

## 触发条件

当用户发送"新闻"、"新闻 [分类]"、或定时任务触发每日摘要时调用此 skill。

## 功能描述

调用 Master Agent 的新闻处理流程：
1. 采集新闻（通过 Collector Agent）
2. 解析内容（通过 Parser Agent）
3. 质量筛选（通过 Filter Agent）
4. 生成摘要（通过 Summarizer Agent）
5. 推送用户（通过 Distributor Agent + qqbot_channel_api）

## 调用方式

在 OpenClaw Agent 会话中：

```bash
python newsclaw/master_agent.py --command "新闻" --category "AI"
```

## 参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `--command` | string | 是 | 命令，如 "新闻"、"帮助" |
| `--category` | string | 否 | 新闻分类，如 "AI"、"体育" |
| `--user_id` | string | 否 | 用户 ID，默认 "default" |

## OpenClaw TaskFlow 集成

此 skill 应通过 OpenClaw TaskFlow 编排子 Agent：

```yaml
workflow:
  name: news_digest
  steps:
    - name: collect
      agent: newsclaw-collector
      action: fetch_news
    - name: parse
      agent: newsclaw-parser
      action: parse_batch
      depends: collect
    - name: filter
      agent: newsclaw-filter
      action: filter_quality
      depends: parse
    - name: summarize
      agent: newsclaw-summarizer
      action: generate_summary
      depends: filter
    - name: push
      agent: newsclaw-distributor
      action: send_to_user
      depends: summarize
      tool: qqbot_channel_api
```

## 定时任务 Cron 配置

建议在 OpenClaw 中配置以下定时任务：

| 任务 | Cron | 说明 |
|------|------|------|
| 早间推送 | `0 8 * * *` | 8:00 发送早间新闻 |
| 午间推送 | `0 12 * * *` | 12:00 发送午间快讯 |
| 晚间推送 | `0 18 * * *` | 18:00 发送晚间摘要 |