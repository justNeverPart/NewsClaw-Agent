# NewsClaw-Agent 用户使用指南

## 1. 项目简介

NewsClaw-Agent 是一个基于 OpenClaw 框架的多 Agent 协同智能新闻推送系统，能够自动采集、过滤、生成摘要并通过 QQ 推送热点新闻。

### 核心功能

- 多源新闻采集（RSS、网页、搜索引擎）
- 自动质量筛选
- AI 摘要生成
- QQ 定时推送

### 系统架构

```
新闻源 → 采集Agent → 解析Agent → 筛选Agent → 摘要Agent → 分发Agent → QQ推送
```

---

## 2. 环境准备

### 2.1 系统要求

- Python 3.10+
- SQLite 3
- 网络连接（访问新闻源）

### 2.2 创建 Conda 环境

```bash
# 创建新环境
conda create -n newsclaw python=3.10

# 激活环境
conda activate newsclaw

# 安装依赖
pip install -r requirements.txt
```

### 2.3 依赖列表

```
requests>=2.28.0
feedparser>=6.0.0
beautifulsoup4>=4.12.0
pyyaml>=6.0
chardet>=5.0.0
apScheduler>=3.10.0
lxml>=4.9.0
```

---

## 3. 安装步骤

### 3.1 克隆项目

```bash
cd /path/to/NewsClaw-Agent
```

### 3.2 初始化数据库

```bash
python scripts/init_db.py
```

初始化成功后会创建 `data/newsclaw.db` 数据库文件。

### 3.3 验证安装

```bash
python -c "from agents.collector.collector import CollectorAgent; print('安装成功')"
```

---

## 4. 配置说明

### 4.1 新闻源配置

编辑 `config/news_sources.yaml`：

```yaml
sources:
  # IT之家 RSS - 科技新闻
  - name: "IT之家"
    type: "rss"
    url: "https://www.ithome.com/rss/"
    category: "科技"
    refresh_interval: 30
    enabled: true

  # 36氪 - 科技创业新闻
  - name: "36氪"
    type: "rss"
    url: "https://36kr.com/feed"
    category: "科技"
    refresh_interval: 30
    enabled: true
```

#### 新闻源类型

| type | 说明 | 必需参数 |
|------|------|---------|
| `rss` | RSS 订阅源 | `url` |
| `search` | 搜索引擎 | `keywords`, `max_results` |
| `custom` | 自定义网页 | `url` |
| `api` | 新闻 API | `url`, `params` |

#### 添加 RSS 源示例

```yaml
sources:
  - name: "我的RSS源"
    type: "rss"
    url: "https://example.com/feed.xml"
    category: "分类名称"
    refresh_interval: 30
    enabled: true
```

#### 添加搜索引擎源示例

```yaml
sources:
  - name: "AI新闻搜索"
    type: "search"
    keywords: ["人工智能", "AI", "大模型"]
    max_results: 20
    category: "AI"
    refresh_interval: 30
    enabled: true
```

### 4.2 用户偏好配置

编辑 `config/user_preferences.yaml`：

```yaml
user_id: "default_user"
interests:
  - "AI"
  - "体育"
  - "科技"
blocked_sources: []
push_times:
  - "08:00"
  - "12:00"
  - "18:00"
quiet_hours:
  start: "22:00"
  end: "08:00"
language_preference: "zh"
max_daily_push: 3
push_enabled: true
```

#### 配置项说明

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| `interests` | 感兴趣的新闻分类 | `["AI", "体育", "科技"]` |
| `blocked_sources` | 屏蔽的新闻源 | `[]` |
| `push_times` | 推送时间（24小时制） | `["08:00", "12:00", "18:00"]` |
| `quiet_hours` | 免打扰时段 | `{"start": "22:00", "end": "08:00"}` |
| `max_daily_push` | 每日推送上限 | `3` |
| `push_enabled` | 是否启用推送 | `true` |

---

## 5. 使用方法

### 5.1 手动运行新闻采集

```bash
python scripts/run_daily_digest.py
```

输出示例：

```
============================================================
NewsClaw-Agent 每日摘要
============================================================
[1/6] 📡 采集新闻...
开始采集，共 2 个新闻源...
  [IT之家] 采集到 20 条
  [36氪] 采集到 20 条
采集完成，共 40 条，去重后 40 条
        采集到 40 条原始新闻

[2/6] 🔍 解析内容...
...

[3/6] ⚖️ 质量筛选...
...

[4/6] 📝 生成摘要...
...

[5/6] 🔔 构建推送...
...

[6/6] 📤 推送QQ...
...
```

### 5.2 启动定时任务

```bash
python scripts/scheduler.py
```

定时任务会按照 `push_times` 配置的时间自动推送新闻。

### 5.3 运行测试

```bash
# 运行所有测试
python -m pytest tests/ -v

# 运行特定测试
python -m pytest tests/test_collector.py -v
```

### 5.4 离线模式测试

如果没有网络连接或需要测试流程，可以使用模拟数据：

```python
import asyncio
from datetime import datetime
from scripts.models import ParsedNews, NewsSummary
from agents.filter.filter import FilterAgent
from agents.summarizer.summarizer import SummarizerAgent
from agents.distributor.distributor import DistributorAgent

# 创建模拟新闻
mock_news = ParsedNews(
    title="测试新闻标题",
    content="新闻内容..." * 10,
    source="测试源",
    source_url="https://example.com",
    published_at=datetime.now(),
    categories=["测试"],
    language="zh"
)

# 质量筛选
filter_agent = FilterAgent()
filter_agent.score_news(mock_news)
filtered = filter_agent.filter_batch([mock_news])

# 生成摘要
summarizer = SummarizerAgent()
summaries = summarizer.summarize_batch(filtered)

# 推送
distributor = DistributorAgent()
result = distributor.push_daily_digest(list(zip(filtered, summaries)), "user_id")
```

---

## 6. 新闻源推荐

### 国内可用 RSS 源

| 名称 | RSS 地址 | 分类 |
|------|----------|------|
| IT之家 | `https://www.ithome.com/rss/` | 科技 |
| 36氪 | `https://36kr.com/feed` | 科技、创业 |

### 验证 RSS 源是否可用

```python
import feedparser

feed = feedparser.parse("https://example.com/feed.xml")
if feed.get('entries'):
    print(f"可用，获取到 {len(feed.entries)} 条新闻")
else:
    print("不可用或返回为空")
```

---

## 7. 常见问题

### Q1: 采集到 0 条新闻

**可能原因：**
- 新闻源 URL 不可用或被屏蔽
- 网络连接问题
- RSS 返回格式不支持

**解决方法：**
1. 检查 `config/news_sources.yaml` 中的 URL 是否正确
2. 手动访问 RSS URL 验证是否可用
3. 尝试更换其他新闻源

### Q2: 中文显示乱码

**可能原因：**
- 网页编码检测失败

**解决方法：**
系统已集成 chardet 编码检测，如仍有问题，检查：
1. 目标网站是否可访问
2. 尝试使用 RSS 源代替网页采集

### Q3: QQ 推送失败

**可能原因：**
- 免打扰时段内推送
- 推送功能未配置

**解决方法：**
1. 检查 `quiet_hours` 配置，确保当前时间不在免打扰时段
2. 检查 QQ 推送配置是否正确（需要 QQ 机器人接口）

### Q4: 如何添加新的新闻源？

**步骤：**
1. 确认新闻源提供 RSS 订阅或网页访问
2. 编辑 `config/news_sources.yaml`，添加新源配置
3. 重启采集任务

### Q5: 如何调整质量筛选标准？

编辑 `config/filter_rules.yaml` 或 `agents/filter/filter.py` 中的筛选规则：

```yaml
filter_rules:
  min_quality_score: 0.6   # 质量分数阈值
  min_content_length: 200   # 最小内容长度
  max_age_hours: 24         # 最大时效（小时）
  languages: ["zh", "en"]    # 支持的语言
```

---

## 8. 项目结构

```
NewsClaw-Agent/
├── agents/                    # Agent 实现
│   ├── collector/            # 采集 Agent
│   ├── parser/               # 解析 Agent
│   ├── filter/               # 筛选 Agent
│   ├── summarizer/           # 摘要 Agent
│   └── distributor/          # 分发 Agent
├── skills/                   # Skill 工具集
│   ├── fetch_rss/            # RSS 采集
│   ├── fetch_webpage/        # 网页抓取
│   ├── parse_html/           # HTML 解析
│   └── push_qq/              # QQ 推送
├── scripts/                  # 脚本工具
│   ├── init_db.py            # 数据库初始化
│   ├── run_daily_digest.py   # 每日摘要
│   └── scheduler.py          # 定时调度
├── config/                   # 配置文件
│   ├── news_sources.yaml     # 新闻源配置
│   └── user_preferences.yaml # 用户偏好
├── data/                     # 数据目录
│   └── newsclaw.db          # SQLite 数据库
└── tests/                    # 单元测试
```

---

## 9. 联系方式

如有问题，请检查：
1. 项目 GitHub Issues
2. 查看 `scripts/logger.py` 中的日志输出
3. 确认所有依赖已正确安装
