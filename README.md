# 项目描述
本项目基于OpenClaw框架设计并实现了一个多Agent协同的智能新闻推送系统，通过构建“新闻采集、内容解析、质量筛选、摘要生成与消息分发”的完整流程，实现每日定时向用户QQ推送涵盖AI、体育等多领域的热点新闻。系统采用多Agent架构对任务进行解耦，并结合Skill封装机制实现工具调用标准化，同时引入实时数据获取与大模型内容理解能力，有效提升信息时效性与内容质量，降低传统大模型在开放域场景中的幻觉问题。

# 项目需求

## 一、系统架构设计

### 1.1 整体架构

采用多Agent流水线架构，将新闻处理流程分解为5个专业Agent：

```
[定时触发/Cron] → [Master协调] → [采集→解析→筛选→摘要→分发]
                                                    ↓
                                               [QQ渠道推送]
```

**Agent职责划分：**

| Agent名称 | 角色定位 | 核心职责 |
|-----------|----------|----------|
| Master Agent | 任务协调者 | 工作流编排、状态管理、任务分配决策 |
| Collector Agent | 采集专家 | 多源并行采集、URL去重、数据标准化 |
| Parser Agent | 解析专家 | HTML正文提取、元数据提取、多语言支持 |
| Filter Agent | 筛选专家 | 质量评分、相关性判断、关键词过滤 |
| Summarizer Agent | 摘要专家 | 关键信息提取、多风格摘要生成 |
| Distributor Agent | 分发专家 | 富媒体构建、QQ渠道适配、推送状态追踪 |

### 1.2 数据流向

```
新闻源(RSS/网页/API)
    ↓
Collector采集 → 去重+标准化
    ↓
Parser解析 → 结构化数据(ParsedNews)
    ↓
Filter评分筛选 → 高质量新闻(quality_score ≥ 0.6)
    ↓
Summarizer生成 → 多版本摘要
    ↓
Distributor分发 → QQ推送 → 推送记录
```

---

## 二、功能模块需求

### 2.1 新闻采集模块 (Collector Agent)

**功能要求：**
- 支持RSS订阅源抓取（feedparser库）
- 支持网页爬取（requests + BeautifulSoup4）
- 支持新闻API调用（NewsAPI等）
- 支持搜索引擎关键词搜索（DuckDuckGo）

**新闻源配置示例：**

```yaml
sources:
  - name: "AI领域"
    type: "rss"
    url: "https://feeds.feedburner.com/TechCrunch/Ai"
    category: "AI"
    refresh_interval: 30

  - name: "体育新闻"
    type: "search"
    engine: "duckduckgo"
    keywords: ["NBA", "欧冠", "世界杯"]
    max_results: 20

  - name: "科技前沿"
    type: "api"
    provider: "newsapi"
    endpoint: "https://newsapi.org/v2/top-headlines"
    params: { "category": "technology", "country": "cn" }
```

**技术要求：**
- 使用asyncio实现并行采集
- 基于URL+标题hash实现去重
- 每个源设置请求间隔（≥30秒）避免封禁
- 失败请求最多重试3次，指数退避策略

### 2.2 内容解析模块 (Parser Agent)

**输出数据结构：**

```python
@dataclass
class ParsedNews:
    id: str                      # UUID唯一标识
    title: str                   # 新闻标题
    content: str                 # 正文内容
    summary: str                 # 简短摘要(200字内)
    source: str                  # 来源网站名
    source_url: str               # 原始链接
    author: Optional[str]        # 作者
    published_at: datetime       # 发布时间
    categories: List[str]        # 分类标签
    images: List[str]            # 图片URL列表
    language: str                 # 语言代码(zh/en)
    keywords: List[str]           # 关键词
    quality_score: float          # 初始质量分
    parse_timestamp: datetime    # 解析时间
```

**技术要求：**
- 使用trafilatura或newspaper3k提取正文
- 自动检测语言(zh-cn/en-us)
- 标准化时间格式为ISO8601
- 提取首图作为封面图

### 2.3 质量筛选模块 (Filter Agent)

**质量评分维度：**

| 维度 | 权重 | 评估方法 |
|------|------|----------|
| 内容完整性 | 20% | 正文长度≥200字、有图片 |
| 时效性 | 25% | 发布时间≤24小时 |
| 原创性 | 15% | 与已有新闻相似度<80% |
| 信息密度 | 20% | 实体提及数量≥3 |
| 可读性 | 20% | 句子复杂度适中 |

**筛选规则配置：**

```yaml
filter_rules:
  min_quality_score: 0.6
  min_content_length: 200
  max_age_hours: 24
  require_image: false
  languages: ["zh", "en"]
  blocked_keywords: ["广告", "推广", "敏感词"]
```

**相关性判断：**
- 用户配置的关键词匹配（AND/OR逻辑）
- 用户关注的分类匹配
- 相似新闻去重（SimHash或TF-IDF）

### 2.4 摘要生成模块 (Summarizer Agent)

**摘要类型规格：**

| 类型 | 长度 | 格式 |
|------|------|------|
| 标题摘要 | 15字内 | 纯文本 |
| 要点摘要 | 50字内 | 纯文本 |
| 详细摘要 | 200字内 | 纯文本 |
| 关键问答 | 3-5个Q&A | 结构化 |

**生成要求：**
- 提取原文关键句子作为摘要基础
- 包含5W1H关键信息（What/Who/When/Where/Why/How）
- 标注信息来源，降低幻觉风险
- 支持中英文摘要生成

### 2.5 消息分发模块 (Distributor Agent)

**推送消息格式：**

```
📰 [分类] 新闻标题

摘要内容（要点摘要50字内）...

🔗 来源: xxx新闻
🕐 时间: x小时前
📊 质量: ★★★★☆

[封面图片]

回复「详情」查看完整 | 「取消」关闭推送
```

**推送策略：**
- 每日推送上限：3条精选新闻
- 仅在用户活跃时段推送（9:00-21:00）
- 支持免打扰模式配置
- 支持富媒体（图片、链接卡片）

---

## 三、数据模型设计

### 3.1 数据库表结构

**news_articles（新闻表）：**
```sql
CREATE TABLE news_articles (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    summary TEXT,
    source VARCHAR(100),
    source_url TEXT UNIQUE,
    author VARCHAR(200),
    published_at DATETIME,
    categories TEXT,       -- JSON数组
    images TEXT,            -- JSON数组
    language VARCHAR(10),
    keywords TEXT,          -- JSON数组
    quality_score REAL DEFAULT 0,
    status TEXT DEFAULT 'new',  -- new/filtered/published/archived
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

**user_preferences（用户配置表）：**
```sql
CREATE TABLE user_preferences (
    user_id TEXT PRIMARY KEY,
    interests TEXT,           -- JSON数组 ["AI", "体育"]
    blocked_sources TEXT,      -- JSON数组
    push_times TEXT,          -- JSON数组 ["09:00", "18:00"]
    quiet_hours TEXT,         -- JSON {"start": "22:00", "end": "08:00"}
    language_preference TEXT DEFAULT 'zh',
    max_daily_push INTEGER DEFAULT 3,
    push_enabled BOOLEAN DEFAULT true,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

**push_records（推送记录表）：**
```sql
CREATE TABLE push_records (
    id TEXT PRIMARY KEY,
    user_id TEXT,
    news_id TEXT,
    push_time DATETIME,
    status TEXT,              -- pending/sent/failed/read
    read_at DATETIME,
    feedback TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (news_id) REFERENCES news_articles(id)
);
```

**news_sources（新闻源配置表）：**
```sql
CREATE TABLE news_sources (
    id TEXT PRIMARY KEY,
    name VARCHAR(100),
    type VARCHAR(50),         -- rss/search/api/custom
    config TEXT,              -- JSON配置
    category VARCHAR(50),
    enabled BOOLEAN DEFAULT true,
    last_fetch DATETIME,
    fetch_count INTEGER DEFAULT 0,
    error_count INTEGER DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

---

## 四、Skill工具设计

### 4.1 Skill清单

| Skill名称 | 触发条件 | 功能描述 |
|-----------|----------|----------|
| fetch_rss | 请求从RSS源获取新闻 | RSS订阅源内容抓取 |
| fetch_webpage | 请求抓取指定网页 | 网页内容抓取 |
| fetch_search | 搜索新闻关键词 | 搜索引擎查询 |
| parse_html | 需要解析HTML内容 | 正文提取+元数据 |
| score_quality | 需要评估新闻质量 | 多维度质量评分 |
| filter_keywords | 需要关键词过滤 | 基于规则的过滤 |
| generate_summary | 需要生成摘要 | 多风格摘要生成 |
| push_qq | 需要推送QQ消息 | QQ文本消息推送 |
| push_image | 需要发送图片 | QQ图片消息推送 |

### 4.2 Skill目录结构

```
skills/
├── fetch_rss/
│   ├── SKILL.md
│   └── main.py
├── fetch_webpage/
│   ├── SKILL.md
│   └── main.py
├── parse_html/
│   ├── SKILL.md
│   └── main.py
├── score_quality/
│   ├── SKILL.md
│   └── main.py
├── generate_summary/
│   ├── SKILL.md
│   └── main.py
└── push_qq/
    ├── SKILL.md
    └── main.py
```

### 4.3 Skill定义示例

```markdown
# fetch_rss Skill

## 触发条件
当用户请求从RSS源获取新闻，或系统需要采集RSS订阅内容时触发

## 使用方法
bash python skills/fetch_rss/main.py --url "https://example.com/feed.xml"

## 参数
- url: RSS订阅源URL（必需）
- max_items: 最大条目数（默认20）
- category: 分类标签（可选）

## 返回
JSON格式的新闻条目列表
```

---

## 五、工作流与定时任务

### 5.1 日间工作流 (Daily Digest)

**触发条件：** 每天8:00、12:00、18:00

**执行步骤：**
1. Collector并行采集各新闻源
2. Parser解析所有采集内容
3. Filter按质量阈值筛选
4. 若筛选结果<5条，放宽条件重试
5. Summarizer生成多版本摘要
6. Distributor批量推送至QQ

### 5.2 实时查询工作流

**触发条件：** 用户发送"新闻"相关指令

**执行步骤：**
1. Master解析用户意图和参数
2. Collector快速采集指定类别
3. Parser即时解析
4. Summarizer生成摘要
5. 直接回复用户

### 5.3 Cron配置

| 任务 | Cron表达式 | 说明 |
|------|------------|------|
| 早间推送 | `0 8 * * *` | 8:00发送早间新闻 |
| 午间推送 | `0 12 * * *` | 12:00发送午间快讯 |
| 晚间推送 | `0 18 * * *` | 18:00发送晚间摘要 |
| 数据更新 | `30 */2 * * *` | 每2小时更新新闻数据 |

---

## 六、用户交互设计

### 6.1 QQ消息命令

| 命令 | 功能 | 示例 |
|------|------|------|
| `新闻` | 获取最新摘要 | `新闻` |
| `新闻 [分类]` | 获取指定分类 | `新闻 AI` |
| `新闻 详情 [id]` | 查看详细摘要 | `新闻 详情 abc123` |
| `取消推送` | 暂停推送 | `取消推送` |
| `恢复推送` | 恢复推送 | `恢复推送` |
| `设置偏好` | 配置兴趣标签 | `设置偏好 AI,体育` |
| `推送时间` | 设置推送时段 | `推送时间 09:00,18:00` |
| `帮助` | 显示帮助信息 | `帮助` |

### 6.2 自然语言交互

```
用户: 今天有什么AI新闻？
Agent: 根据您关注的AI领域，今日热点：
      1. [GPT-5新进展] - OpenAI CEO透露...
      2. [Claude新版本] - Anthropic发布...
      3. [国产大模型] - 百度发布文心4.0...
      回复「1/2/3」查看详情
```

---

## 七、技术选型

| 组件 | 技术选型 | 用途 |
|------|----------|------|
| 框架基础 | OpenClaw | Agent运行框架 |
| 爬虫 | requests + BeautifulSoup4 | 网页抓取 |
| RSS解析 | feedparser | RSS/Atom订阅 |
| 正文提取 | trafilatura | 智能正文提取 |
| LLM调用 | MiniMax / Claude | 摘要生成、质量评分 |
| 数据库 | SQLite | 数据持久化 |
| 调度 | APScheduler | 定时任务 |
| QQ推送 | QQ渠道插件 | 消息分发 |

---

## 八、项目目录结构

```
NewsClaw-Agent/
├── README.md                    # 项目文档
├── config/
│   ├── openclaw.json            # OpenClaw主配置
│   ├── news_sources.yaml        # 新闻源配置
│   └── user_preferences.yaml    # 用户偏好配置
├── agents/
│   ├── master/                  # 协调Agent
│   │   ├── SOUL.md
│   │   └── AGENTS.md
│   ├── collector/               # 采集Agent
│   │   ├── SOUL.md
│   │   └── AGENTS.md
│   ├── parser/                  # 解析Agent
│   ├── filter/                  # 筛选Agent
│   ├── summarizer/              # 摘要Agent
│   └── distributor/             # 分发Agent
├── skills/                      # Skill工具集
│   ├── fetch_rss/
│   ├── fetch_webpage/
│   ├── parse_html/
│   ├── score_quality/
│   ├── generate_summary/
│   └── push_qq/
├── data/
│   ├── newsclaw.db              # SQLite数据库
│   └── cache/                   # 缓存目录
├── memory/                      # 记忆存储
├── scripts/
│   ├── init_db.py               # 数据库初始化
│   └── run_daily_digest.py      # 手动运行日报
└── tests/                       # 单元测试
    ├── test_collector.py
    ├── test_parser.py
    ├── test_filter.py
    └── test_integration.py
```

---

## 九、实施里程碑

| 阶段 | 时间 | 目标 |
|------|------|------|
| Phase 1 | Week 1 | 基础框架搭建、目录结构、数据库初始化 |
| Phase 2 | Week 2 | Collector+Parser Agent实现、采集解析Skill |
| Phase 3 | Week 3 | Filter+Summarizer Agent实现、质量评分+摘要Skill |
| Phase 4 | Week 4 | Distributor Agent实现、QQ推送、定时任务 |
| Phase 5 | Week 5 | 优化迭代、错误处理、单元测试 |

---

## 十、风险与对策

| 风险 | 影响 | 对策 |
|------|------|------|
| 新闻源不可用 | 数据缺失 | 多源冗余配置 |
| LLM幻觉 | 内容错误 | 事实标注+来源追溯 |
| 频率限制 | 采集失败 | 速率控制+退避重试 |
| 推送骚扰 | 用户流失 | 免打扰模式+用户控制 |

---

## 十一、快速开始

### 安装依赖
```bash
pip install -r requirements.txt
```

### 初始化数据库
```bash
python scripts/init_db.py
```

### 运行每日摘要
```bash
python scripts/run_daily_digest.py
```

### 启动定时任务调度器
```bash
python scripts/scheduler.py
```

### 运行测试
```bash
python -m pytest tests/ -v
```

### 项目结构
```
NewsClaw-Agent/
├── agents/           # Agent实现
│   ├── master/       # 协调Agent
│   ├── collector/    # 采集Agent
│   ├── parser/       # 解析Agent
│   ├── filter/       # 筛选Agent
│   ├── summarizer/   # 摘要Agent
│   └── distributor/  # 分发Agent
├── skills/           # Skill工具集
│   ├── fetch_rss/    # RSS采集
│   ├── fetch_webpage/# 网页抓取
│   ├── parse_html/   # HTML解析
│   ├── fetch_search/ # 搜索引擎
│   ├── score_quality/# 质量评分
│   ├── generate_summary/# 摘要生成
│   └── push_qq/      # QQ推送
├── scripts/          # 脚本工具
│   ├── init_db.py    # 数据库初始化
│   ├── run_daily_digest.py  # 每日摘要
│   ├── scheduler.py  # 定时调度
│   ├── db.py         # 数据库操作
│   ├── models.py     # 数据模型
│   └── logger.py     # 日志系统
├── config/           # 配置文件
│   ├── openclaw.json
│   ├── news_sources.yaml
│   └── user_preferences.yaml
├── tests/            # 单元测试
├── data/             # 数据目录
│   └── newsclaw.db   # SQLite数据库
└── requirements.txt   # Python依赖
```