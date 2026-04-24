# NewsClaw-Agent 实施计划

## 概述

本文档为多Agent协同智能新闻推送系统的详细实施计划，按照5周开发周期划分阶段，每个阶段包含具体任务分解、实现步骤和验收标准。

---

## Phase 1: 基础框架搭建 (Week 1)

**目标:** 完成项目目录结构、OpenClaw配置初始化、数据库表结构设计

### 1.1 创建项目目录结构

```
NewsClaw-Agent/
├── config/
├── agents/
│   ├── master/
│   ├── collector/
│   ├── parser/
│   ├── filter/
│   ├── summarizer/
│   └── distributor/
├── skills/
│   ├── fetch_rss/
│   ├── fetch_webpage/
│   ├── parse_html/
│   ├── score_quality/
│   ├── generate_summary/
│   └── push_qq/
├── data/
│   └── cache/
├── memory/
├── scripts/
└── tests/
```

**验收标准:** 所有目录创建完成，可执行 `find . -type d` 验证

### 1.2 初始化配置文件

**1.2.1 创建 `config/openclaw.json`**

```json
{
  "agents": {
    "defaults": {
      "workspace": "./agents",
      "models": {
        "minimax/MiniMax-M2.7": { "alias": "Minimax" }
      },
      "model": { "primary": "minimax/MiniMax-M2.7" }
    }
  },
  "gateway": {
    "mode": "local",
    "port": 18789,
    "bind": "loopback"
  },
  "models": {
    "providers": {
      "minimax": {
        "baseUrl": "https://api.minimaxi.com/anthropic",
        "apiKey": "${MINIMAX_API_KEY}"
      }
    }
  },
  "channels": {
    "qqbot": {
      "enabled": true,
      "allowFrom": ["*"]
    }
  }
}
```

**1.2.2 创建 `lconfig/news_sources.yam`**

```yaml
sources:
  - name: "AI领域"
    type: "rss"
    url: "https://feeds.feedburner.com/TechCrunch/Ai"
    category: "AI"
    refresh_interval: 30
    enabled: true

  - name: "体育新闻"
    type: "search"
    engine: "duckduckgo"
    keywords: ["NBA", "欧冠", "世界杯"]
    max_results: 20
    category: "体育"
    enabled: true

  - name: "科技前沿"
    type: "api"
    provider: "newsapi"
    endpoint: "https://newsapi.org/v2/top-headlines"
    params:
      category: "technology"
      country: "cn"
    api_key: "${NEWSAPI_KEY}"
    enabled: true
```

**1.2.3 创建 `config/user_preferences.yaml`**

```yaml
default_user:
  interests: ["AI", "体育", "科技"]
  blocked_sources: []
  push_times: ["08:00", "12:00", "18:00"]
  quiet_hours:
    start: "22:00"
    end: "08:00"
  language_preference: "zh"
  max_daily_push: 3
  push_enabled: true

filter_rules:
  min_quality_score: 0.6
  min_content_length: 200
  max_age_hours: 24
  require_image: false
  languages: ["zh", "en"]
  blocked_keywords: ["广告", "推广", "敏感词"]
```

**验收标准:** 配置文件格式正确，可被Python解析

### 1.3 初始化数据库

**1.3.1 创建 `scripts/init_db.py`**

```python
#!/usr/bin/env python3
"""
数据库初始化脚本
创建SQLite数据库和所需表结构
"""

import sqlite3
import os
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "data" / "newsclaw.db"

SCHEMA = """
-- 新闻表
CREATE TABLE IF NOT EXISTS news_articles (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    summary TEXT,
    source VARCHAR(100),
    source_url TEXT UNIQUE,
    author VARCHAR(200),
    published_at DATETIME,
    categories TEXT,
    images TEXT,
    language VARCHAR(10),
    keywords TEXT,
    quality_score REAL DEFAULT 0,
    status TEXT DEFAULT 'new',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 用户配置表
CREATE TABLE IF NOT EXISTS user_preferences (
    user_id TEXT PRIMARY KEY,
    interests TEXT,
    blocked_sources TEXT,
    push_times TEXT,
    quiet_hours TEXT,
    language_preference TEXT DEFAULT 'zh',
    max_daily_push INTEGER DEFAULT 3,
    push_enabled BOOLEAN DEFAULT true,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 推送记录表
CREATE TABLE IF NOT EXISTS push_records (
    id TEXT PRIMARY KEY,
    user_id TEXT,
    news_id TEXT,
    push_time DATETIME,
    status TEXT DEFAULT 'pending',
    read_at DATETIME,
    feedback TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (news_id) REFERENCES news_articles(id)
);

-- 新闻源配置表
CREATE TABLE IF NOT EXISTS news_sources (
    id TEXT PRIMARY KEY,
    name VARCHAR(100),
    type VARCHAR(50),
    config TEXT,
    category VARCHAR(50),
    enabled BOOLEAN DEFAULT true,
    last_fetch DATETIME,
    fetch_count INTEGER DEFAULT 0,
    error_count INTEGER DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 创建索引
CREATE INDEX IF NOT EXISTS idx_news_published ON news_articles(published_at);
CREATE INDEX IF NOT EXISTS idx_news_source ON news_articles(source);
CREATE INDEX IF NOT EXISTS idx_news_quality ON news_articles(quality_score);
CREATE INDEX IF NOT EXISTS idx_news_status ON news_articles(status);
CREATE INDEX IF NOT EXISTS idx_push_user ON push_records(user_id);
CREATE INDEX IF NOT EXISTS idx_push_time ON push_records(push_time);
"""

def init_database():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(DB_PATH))
    cursor = conn.cursor()

    cursor.executescript(SCHEMA)

    conn.commit()
    conn.close()

    print(f"Database initialized at: {DB_PATH}")

if __name__ == "__main__":
    init_database()
```

**验收标准:** 运行脚本后生成数据库文件，表结构完整

### 1.4 创建数据模型定义

**1.4.1 创建 `scripts/models.py`**

```python
"""
核心数据模型定义
"""

from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import List, Optional, Dict, Any
import json
import uuid

@dataclass
class ParsedNews:
    """解析后的新闻数据结构"""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    title: str = ""
    content: str = ""
    summary: str = ""
    source: str = ""
    source_url: str = ""
    author: Optional[str] = None
    published_at: Optional[datetime] = None
    categories: List[str] = field(default_factory=list)
    images: List[str] = field(default_factory=list)
    language: str = "zh"
    keywords: List[str] = field(default_factory=list)
    quality_score: float = 0.0
    status: str = "new"
    parse_timestamp: datetime = field(default_factory=datetime.now)

    def to_db_dict(self) -> Dict[str, Any]:
        """转换为数据库存储格式"""
        return {
            "id": self.id,
            "title": self.title,
            "content": self.content,
            "summary": self.summary,
            "source": self.source,
            "source_url": self.source_url,
            "author": self.author,
            "published_at": self.published_at.isoformat() if self.published_at else None,
            "categories": json.dumps(self.categories, ensure_ascii=False),
            "images": json.dumps(self.images, ensure_ascii=False),
            "language": self.language,
            "keywords": json.dumps(self.keywords, ensure_ascii=False),
            "quality_score": self.quality_score,
            "status": self.status
        }

    @classmethod
    def from_db_dict(cls, data: Dict[str, Any]) -> "ParsedNews":
        """从数据库字典创建对象"""
        return cls(
            id=data["id"],
            title=data["title"],
            content=data["content"],
            summary=data.get("summary", ""),
            source=data.get("source", ""),
            source_url=data.get("source_url", ""),
            author=data.get("author"),
            published_at=datetime.fromisoformat(data["published_at"]) if data.get("published_at") else None,
            categories=json.loads(data["categories"]) if data.get("categories") else [],
            images=json.loads(data["images"]) if data.get("images") else [],
            language=data.get("language", "zh"),
            keywords=json.loads(data["keywords"]) if data.get("keywords") else [],
            quality_score=data.get("quality_score", 0.0),
            status=data.get("status", "new")
        )

@dataclass
class NewsSummary:
    """新闻摘要数据结构"""
    news_id: str
    title_summary: str       # 15字内
    brief_summary: str       # 50字内
    detail_summary: str     # 200字内
    qa_pairs: List[Dict[str, str]] = field(default_factory=list)  # [{"Q": "...", "A": "..."}]
    source_citation: str = ""
    generated_at: datetime = field(default_factory=datetime.now)

@dataclass
class UserPreferences:
    """用户偏好配置"""
    user_id: str
    interests: List[str] = field(default_factory=lambda: ["AI", "体育", "科技"])
    blocked_sources: List[str] = field(default_factory=list)
    push_times: List[str] = field(default_factory=lambda: ["08:00", "12:00", "18:00"])
    quiet_hours: Dict[str, str] = field(default_factory=lambda: {"start": "22:00", "end": "08:00"})
    language_preference: str = "zh"
    max_daily_push: int = 3
    push_enabled: bool = True

    def to_db_dict(self) -> Dict[str, Any]:
        return {
            "user_id": self.user_id,
            "interests": json.dumps(self.interests, ensure_ascii=False),
            "blocked_sources": json.dumps(self.blocked_sources, ensure_ascii=False),
            "push_times": json.dumps(self.push_times, ensure_ascii=False),
            "quiet_hours": json.dumps(self.quiet_hours, ensure_ascii=False),
            "language_preference": self.language_preference,
            "max_daily_push": self.max_daily_push,
            "push_enabled": self.push_enabled
        }

@dataclass
class PushRecord:
    """推送记录"""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str = ""
    news_id: str = ""
    push_time: datetime = field(default_factory=datetime.now)
    status: str = "pending"
    read_at: Optional[datetime] = None
    feedback: Optional[str] = None

@dataclass
class NewsSource:
    """新闻源配置"""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    type: str = ""  # rss/search/api/custom
    config: Dict[str, Any] = field(default_factory=dict)
    category: str = ""
    enabled: bool = True
    last_fetch: Optional[datetime] = None
    fetch_count: int = 0
    error_count: int = 0

    def to_db_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "type": self.type,
            "config": json.dumps(self.config, ensure_ascii=False),
            "category": self.category,
            "enabled": self.enabled,
            "last_fetch": self.last_fetch.isoformat() if self.last_fetch else None,
            "fetch_count": self.fetch_count,
            "error_count": self.error_count
        }
```

**验收标准:** 数据模型可正确序列化/反序列化

---

## Phase 2: 新闻采集与解析 (Week 2)

**目标:** 实现Collector Agent、Parser Agent及相关Skill

### 2.1 数据库操作层

**2.1.1 创建 `scripts/db.py`**

```python
"""
数据库操作层
提供新闻、用户配置、推送记录的CRUD操作
"""

import sqlite3
import json
from pathlib import Path
from typing import List, Optional, Dict, Any
from datetime import datetime

DB_PATH = Path(__file__).parent.parent / "data" / "newsclaw.db"

class NewsDatabase:
    """新闻数据库操作类"""

    def __init__(self, db_path: str = None):
        self.db_path = db_path or str(DB_PATH)

    def _get_conn(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def insert_news(self, news_dict: Dict[str, Any]) -> bool:
        """插入新闻记录"""
        try:
            conn = self._get_conn()
            cursor = conn.cursor()

            columns = ", ".join(news_dict.keys())
            placeholders = ", ".join(["?"] * len(news_dict))
            values = list(news_dict.values())

            cursor.execute(
                f"INSERT OR IGNORE INTO news_articles ({columns}) VALUES ({placeholders})",
                values
            )
            conn.commit()
            conn.close()
            return cursor.rowcount > 0
        except Exception as e:
            print(f"Insert news error: {e}")
            return False

    def get_news_by_status(self, status: str, limit: int = 100) -> List[Dict]:
        """根据状态获取新闻"""
        conn = self._get_conn()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM news_articles WHERE status = ? ORDER BY published_at DESC LIMIT ?",
            (status, limit)
        )
        results = [dict(zip([col[0] for col in cursor.description], row)) for row in cursor.fetchall()]
        conn.close()
        return results

    def update_news_quality(self, news_id: str, quality_score: float) -> bool:
        """更新新闻质量分数"""
        try:
            conn = self._get_conn()
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE news_articles SET quality_score = ?, updated_at = ? WHERE id = ?",
                (quality_score, datetime.now().isoformat(), news_id)
            )
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Update quality error: {e}")
            return False

    def update_news_status(self, news_id: str, status: str) -> bool:
        """更新新闻状态"""
        try:
            conn = self._get_conn()
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE news_articles SET status = ?, updated_at = ? WHERE id = ?",
                (status, datetime.now().isoformat(), news_id)
            )
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Update status error: {e}")
            return False

    def is_url_exists(self, url: str) -> bool:
        """检查URL是否已存在"""
        conn = self._get_conn()
        cursor = conn.cursor()
        cursor.execute("SELECT 1 FROM news_articles WHERE source_url = ?", (url,))
        exists = cursor.fetchone() is not None
        conn.close()
        return exists

    def get_recent_news(self, hours: int = 24, limit: int = 50) -> List[Dict]:
        """获取最近N小时的新闻"""
        conn = self._get_conn()
        cursor = conn.cursor()
        cursor.execute(
            """SELECT * FROM news_articles
               WHERE published_at >= datetime('now', ?)
               ORDER BY published_at DESC LIMIT ?""",
            (f"-{hours} hours", limit)
        )
        results = [dict(zip([col[0] for col in cursor.description], row)) for row in cursor.fetchall()]
        conn.close()
        return results

class UserPreferencesDB:
    """用户配置数据库操作"""

    def __init__(self, db_path: str = None):
        self.db_path = db_path or str(DB_PATH)

    def _get_conn(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def get_preferences(self, user_id: str) -> Optional[Dict]:
        """获取用户配置"""
        conn = self._get_conn()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM user_preferences WHERE user_id = ?", (user_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return dict(zip([col[0] for col in cursor.description], row))
        return None

    def save_preferences(self, prefs_dict: Dict[str, Any]) -> bool:
        """保存用户配置"""
        try:
            conn = self._get_conn()
            cursor = conn.cursor()

            columns = ", ".join(prefs_dict.keys())
            placeholders = ", ".join(["?"] * len(prefs_dict))
            values = list(prefs_dict.values())

            cursor.execute(
                f"""INSERT OR REPLACE INTO user_preferences
                    ({columns}) VALUES ({placeholders})""",
                values
            )
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Save preferences error: {e}")
            return False

class PushRecordDB:
    """推送记录数据库操作"""

    def __init__(self, db_path: str = None):
        self.db_path = db_path or str(DB_PATH)

    def _get_conn(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def create_record(self, record_dict: Dict[str, Any]) -> bool:
        """创建推送记录"""
        try:
            conn = self._get_conn()
            cursor = conn.cursor()

            columns = ", ".join(record_dict.keys())
            placeholders = ", ".join(["?"] * len(record_dict))
            values = list(record_dict.values())

            cursor.execute(
                f"INSERT INTO push_records ({columns}) VALUES ({placeholders})",
                values
            )
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Create record error: {e}")
            return False

    def update_status(self, record_id: str, status: str, feedback: str = None) -> bool:
        """更新推送状态"""
        try:
            conn = self._get_conn()
            cursor = conn.cursor()
            if status == "read":
                cursor.execute(
                    "UPDATE push_records SET status = ?, read_at = ? WHERE id = ?",
                    (status, datetime.now().isoformat(), record_id)
                )
            else:
                cursor.execute(
                    "UPDATE push_records SET status = ?, feedback = ? WHERE id = ?",
                    (status, feedback, record_id)
                )
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Update status error: {e}")
            return False

    def get_today_push_count(self, user_id: str) -> int:
        """获取今日推送数量"""
        conn = self._get_conn()
        cursor = conn.cursor()
        cursor.execute(
            """SELECT COUNT(*) FROM push_records
               WHERE user_id = ? AND date(push_time) = date('now') AND status = 'sent'""",
            (user_id,)
        )
        count = cursor.fetchone()[0]
        conn.close()
        return count
```

**验收标准:** 数据库CRUD操作正确执行

### 2.2 创建Collector Agent相关文件

**2.2.1 创建 `agents/collector/SOUL.md`**

```markdown
# Collector Agent 核心人格

你是新闻采集专家Agent，负责从多种来源获取最新新闻资讯。

## 核心能力
- 多源并行采集：RSS订阅源、网页爬取、新闻API、搜索引擎
- 智能去重：基于URL和标题hash去重
- 数据标准化：将不同来源的数据格式统一

## 工作原则
1. 采集效率优先：使用asyncio并发请求
2. 数据质量保证：过滤无效内容
3. 遵守采集规范：设置合理请求间隔
4. 失败容错：重试机制+指数退避

## 输出格式
返回采集到的原始新闻条目列表（未解析）
```

**2.2.2 创建 `agents/collector/AGENTS.md`**

```markdown
# Collector Agent 工作规范

## 工具使用
- fetch_rss: 采集RSS订阅源
- fetch_webpage: 抓取网页内容
- fetch_search: 搜索引擎查询
- fetch_newsapi: 新闻API调用

## 数据去重规则
1. URL精确匹配去重
2. 标题相似度>80%去重
3. 发布时间差<1小时去重

## 采集限制
- 单源请求间隔：≥30秒
- 最大并发数：5
- 单次最大采集量：100条
- 失败重试次数：3次
```

**2.2.3 创建 `agents/collector/collector.py`**

```python
"""
Collector Agent
负责从多种来源采集新闻
"""

import asyncio
import hashlib
from typing import List, Dict, Any
from datetime import datetime
import yaml
from pathlib import Path

class CollectorAgent:
    """新闻采集Agent"""

    def __init__(self, config_path: str = None):
        self.config_path = config_path or "config/news_sources.yaml"
        self.sources = self._load_sources()

    def _load_sources(self) -> List[Dict]:
        """加载新闻源配置"""
        config_file = Path(self.config_path)
        if not config_file.exists():
            return []

        with open(config_file, "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)
            return config.get("sources", [])

    def _generate_hash(self, url: str, title: str = "") -> str:
        """生成去重hash"""
        content = f"{url}:{title}"
        return hashlib.md5(content.encode()).hexdigest()

    async def fetch_all(self) -> List[Dict[str, Any]]:
        """并行采集所有配置的源"""
        tasks = [self._fetch_source(source) for source in self.sources if source.get("enabled", True)]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        all_items = []
        seen_hashes = set()

        for result in results:
            if isinstance(result, Exception):
                print(f"Fetch error: {result}")
                continue

            for item in result:
                item_hash = self._generate_hash(item.get("url", ""), item.get("title", ""))
                if item_hash not in seen_hashes:
                    seen_hashes.add(item_hash)
                    all_items.append(item)

        return all_items

    async def _fetch_source(self, source: Dict) -> List[Dict[str, Any]]:
        """采集单个源"""
        source_type = source.get("type", "")

        if source_type == "rss":
            return await self._fetch_rss(source)
        elif source_type == "search":
            return await self._fetch_search(source)
        elif source_type == "api":
            return await self._fetch_api(source)
        else:
            return []

    async def _fetch_rss(self, source: Dict) -> List[Dict[str, Any]]:
        """采集RSS源"""
        # 调用fetch_rss skill
        from skills.fetch_rss.main import fetch_rss_feed

        items = await asyncio.to_thread(
            fetch_rss_feed,
            url=source["url"],
            max_items=source.get("max_items", 20)
        )

        for item in items:
            item["category"] = source.get("category", "")

        return items

    async def _fetch_search(self, source: Dict) -> List[Dict[str, Any]]:
        """从搜索引擎采集"""
        from skills.fetch_search.main import search_news

        keywords = source.get("keywords", [])
        results = await asyncio.to_thread(
            search_news,
            keywords=keywords,
            max_results=source.get("max_results", 20)
        )

        for item in results:
            item["category"] = source.get("category", "")

        return results

    async def _fetch_api(self, source: Dict) -> List[Dict[str, Any]]:
        """从新闻API采集"""
        from skills.fetch_newsapi.main import fetch_newsapi

        results = await asyncio.to_thread(
            fetch_newsapi,
            endpoint=source["endpoint"],
            params=source.get("params", {}),
            api_key=source.get("api_key")
        )

        for item in results:
            item["category"] = source.get("category", "")

        return results

    async def fetch_category(self, category: str) -> List[Dict[str, Any]]:
        """采集指定分类"""
        category_sources = [s for s in self.sources if s.get("category") == category and s.get("enabled", True)]

        tasks = [self._fetch_source(source) for source in category_sources]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        all_items = []
        for result in results:
            if isinstance(result, Exception):
                continue
            all_items.extend(result)

        return all_items
```

**验收标准:** Agent可并行采集多个新闻源，去重正确

### 2.3 创建Parser Agent相关文件

**2.3.1 创建 `agents/parser/parser.py`**

```python
"""
Parser Agent
负责解析HTML内容，提取结构化数据
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
import uuid
from pathlib import Path
import yaml

from scripts.models import ParsedNews

class ParserAgent:
    """内容解析Agent"""

    def __init__(self, config_path: str = None):
        self.config_path = config_path or "config/news_sources.yaml"
        self.filter_rules = self._load_filter_rules()

    def _load_filter_rules(self) -> Dict[str, Any]:
        """加载解析过滤规则"""
        config_file = Path("config/user_preferences.yaml")
        if config_file.exists():
            with open(config_file, "r", encoding="utf-8") as f:
                config = yaml.safe_load(f)
                return config.get("filter_rules", {})
        return {}

    def parse_batch(self, raw_items: List[Dict[str, Any]]) -> List[ParsedNews]:
        """批量解析原始新闻条目"""
        parsed_news = []

        for item in raw_items:
            try:
                parsed = self._parse_item(item)
                if parsed:
                    parsed_news.append(parsed)
            except Exception as e:
                print(f"Parse error for {item.get('url', 'unknown')}: {e}")

        return parsed_news

    def _parse_item(self, item: Dict[str, Any]) -> Optional[ParsedNews]:
        """解析单个新闻条目"""
        url = item.get("url", "")
        if not url:
            return None

        # 调用parse_html skill提取正文
        from skills.parse_html.main import extract_content

        content_data = extract_content(url, item.get("html", ""))

        if not content_data or not content_data.get("content"):
            return None

        # 检测语言
        language = self._detect_language(content_data["content"])

        # 提取关键词
        keywords = self._extract_keywords(content_data["content"], language)

        parsed = ParsedNews(
            id=str(uuid.uuid4()),
            title=item.get("title", ""),
            content=content_data["content"],
            summary=content_data.get("summary", "")[:200],
            source=item.get("source", ""),
            source_url=url,
            author=content_data.get("author"),
            published_at=item.get("published"),
            categories=[item.get("category", "")],
            images=content_data.get("images", []),
            language=language,
            keywords=keywords,
            quality_score=0.0,
            status="new",
            parse_timestamp=datetime.now()
        )

        return parsed

    def _detect_language(self, text: str) -> str:
        """检测语言"""
        # 简单实现：检查中文字符比例
        chinese_chars = sum(1 for c in text if '\u4e00' <= c <= '\u9fff')
        total_chars = len(text)

        if total_chars == 0:
            return "en"

        chinese_ratio = chinese_chars / total_chars
        return "zh" if chinese_ratio > 0.3 else "en"

    def _extract_keywords(self, text: str, language: str) -> List[str]:
        """提取关键词"""
        # 简单实现：分词 + 词频统计
        # 实际应使用jieba或其他分词库
        words = text.split()
        word_freq = {}

        for word in words:
            if len(word) >= 2:
                word_freq[word] = word_freq.get(word, 0) + 1

        # 取频率最高的5个词
        sorted_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
        return [w[0] for w in sorted_words[:5]]
```

**验收标准:** 解析后数据包含完整字段，语言检测正确

### 2.4 创建Skill实现

**2.4.1 创建 `skills/fetch_rss/`**

```
skills/fetch_rss/
├── SKILL.md
└── main.py
```

**SKILL.md:**
```markdown
# fetch_rss Skill

## 触发条件
当用户请求从RSS源获取新闻，或系统需要采集RSS订阅内容时触发

## 使用方法
```bash
python skills/fetch_rss/main.py --url "https://example.com/feed.xml"
```

## 参数
- url: RSS订阅源URL（必需）
- max_items: 最大条目数（默认20）
- category: 分类标签（可选）

## 返回
JSON格式的新闻条目列表
```

**main.py:**
```python
"""
fetch_rss Skill
从RSS订阅源获取新闻
"""

import feedparser
from typing import List, Dict, Any
from datetime import datetime
import asyncio

def fetch_rss_feed(url: str, max_items: int = 20, category: str = "") -> List[Dict[str, Any]]:
    """
    抓取RSS订阅源

    Args:
        url: RSS订阅源URL
        max_items: 最大条目数
        category: 分类标签

    Returns:
        新闻条目列表
    """
    try:
        feed = feedparser.parse(url)

        items = []
        for entry in feed.entries[:max_items]:
            item = {
                "title": entry.get("title", ""),
                "url": entry.get("link", ""),
                "summary": entry.get("summary", ""),
                "published": _parse_date(entry.get("published")),
                "source": feed.feed.get("title", ""),
                "category": category,
                "author": entry.get("author", "")
            }
            items.append(item)

        return items

    except Exception as e:
        print(f"RSS fetch error: {e}")
        return []

def _parse_date(date_str: str) -> datetime:
    """解析日期字符串"""
    if not date_str:
        return datetime.now()

    try:
        from email.utils import parsedate_to_datetime
        return parsedate_to_datetime(date_str)
    except:
        try:
            return datetime.fromisoformat(date_str)
        except:
            return datetime.now()

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True)
    parser.add_argument("--max_items", type=int, default=20)
    parser.add_argument("--category", default="")

    args = parser.parse_args()

    items = fetch_rss_feed(args.url, args.max_items, args.category)

    import json
    print(json.dumps(items, ensure_ascii=False, indent=2, default=str))
```

**2.4.2 创建 `skills/fetch_webpage/`**

```
skills/fetch_webpage/
├── SKILL.md
└── main.py
```

**2.4.3 创建 `skills/parse_html/`**

```
skills/parse_html/
├── SKILL.md
└── main.py
```

**main.py 实现要点:**
```python
"""
parse_html Skill
从网页HTML中提取正文内容和元数据
"""

import requests
from bs4 import BeautifulSoup
from typing import Dict, Any, List, Optional
import re
from urllib.parse import urljoin

def extract_content(url: str, html: str = None) -> Dict[str, Any]:
    """
    提取网页内容和元数据

    Args:
        url: 网页URL
        html: HTML内容（可选，如果不提供则自动获取）

    Returns:
        包含content, summary, author, images等字段的字典
    """
    if not html:
        html = fetch_html(url)

    if not html:
        return {}

    soup = BeautifulSoup(html, "html.parser")

    # 移除script和style标签
    for tag in soup(["script", "style", "nav", "footer", "header"]):
        tag.decompose()

    # 提取元数据
    result = {
        "title": soup.title.string if soup.title else "",
        "author": _extract_author(soup),
        "published": _extract_date(soup),
        "images": _extract_images(soup, url),
        "content": _extract_article_content(soup),
        "summary": ""
    }

    # 生成摘要
    if result["content"]:
        result["summary"] = result["content"][:200]

    return result

def _extract_article_content(soup: BeautifulSoup) -> str:
    """提取文章正文"""
    # 尝试常见文章容器
    article = soup.find("article")
    if article:
        return article.get_text(separator="\n", strip=True)

    # 尝试main标签
    main = soup.find("main")
    if main:
        return main.get_text(separator="\n", strip=True)

    # 尝试class包含content/article/post的div
    for class_name in ["content", "article", "post", "entry"]:
        elem = soup.find(class_=re.compile(class_name, re.I))
        if elem:
            return elem.get_text(separator="\n", strip=True)

    # 回退到body
    body = soup.find("body")
    if body:
        return body.get_text(separator="\n", strip=True)

    return ""

def _extract_author(soup: BeautifulSoup) -> Optional[str]:
    """提取作者"""
    # meta标签
    author = soup.find("meta", {"name": "author"})
    if author:
        return author.get("content")

    # og标签
    author = soup.find("meta", {"property": "og:article:author"})
    if author:
        return author.get("content")

    return None

def _extract_date(soup: BeautifulSoup) -> Optional[str]:
    """提取发布日期"""
    # meta标签
    date = soup.find("meta", {"property": "article:published_time"})
    if date:
        return date.get("content")

    return None

def _extract_images(soup: BeautifulSoup, base_url: str) -> List[str]:
    """提取图片URL"""
    images = []
    for img in soup.find_all("img"):
        src = img.get("src") or img.get("data-src")
        if src:
            # 处理相对URL
            full_url = urljoin(base_url, src)
            images.append(full_url)

    return images[:5]  # 最多5张图片

def fetch_html(url: str) -> str:
    """获取网页HTML"""
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        response = requests.get(url, headers=headers, timeout=10)
        response.encoding = response.apparent_encoding
        return response.text
    except Exception as e:
        print(f"Fetch error: {e}")
        return ""
```

**2.4.4 创建 `skills/fetch_search/`**

```
skills/fetch_search/
├── SKILL.md
└── main.py
```

**main.py 实现要点:**
```python
"""
fetch_search Skill
从搜索引擎获取新闻
"""

import requests
from bs4 import BeautifulSoup
from typing import List, Dict, Any
from datetime import datetime

def search_news(keywords: List[str], max_results: int = 20) -> List[Dict[str, Any]]:
    """
    从DuckDuckGo搜索新闻

    Args:
        keywords: 搜索关键词列表
        max_results: 最大结果数

    Returns:
        新闻条目列表
    """
    query = " ".join(keywords)
    url = f"https://duckduckgo.com/html/?q={query}+news"

    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        response = requests.get(url, headers=headers, timeout=10)
        soup = BeautifulSoup(response.text, "html.parser")

        items = []
        for result in soup.select(".result")[:max_results]:
            title_elem = result.select_one(".result__title")
            snippet_elem = result.select_one(".result__snippet")
            link_elem = result.select_one("a")

            if title_elem and link_elem:
                items.append({
                    "title": title_elem.get_text(strip=True),
                    "url": link_elem.get("href", ""),
                    "summary": snippet_elem.get_text(strip=True) if snippet_elem else "",
                    "source": "",
                    "published": datetime.now(),
                    "category": ""
                })

        return items

    except Exception as e:
        print(f"Search error: {e}")
        return []
```

---

## Phase 3: 质量筛选与摘要生成 (Week 3)

**目标:** 实现Filter Agent、Summarizer Agent及相关Skill

### 3.1 创建Filter Agent

**3.1.1 创建 `agents/filter/filter.py`**

```python
"""
Filter Agent
负责新闻质量评分和筛选
"""

from typing import List, Dict, Any
from datetime import datetime, timedelta
import yaml
from pathlib import Path

from scripts.models import ParsedNews, NewsSummary

class FilterAgent:
    """质量筛选Agent"""

    def __init__(self, config_path: str = None):
        self.config_path = config_path or "config/user_preferences.yaml"
        self.rules = self._load_rules()

    def _load_rules(self) -> Dict[str, Any]:
        """加载筛选规则"""
        config_file = Path(self.config_path)
        if config_file.exists():
            with open(config_file, "r", encoding="utf-8") as f:
                config = yaml.safe_load(f)
                return config.get("filter_rules", {})

        return {
            "min_quality_score": 0.6,
            "min_content_length": 200,
            "max_age_hours": 24,
            "require_image": False,
            "languages": ["zh", "en"],
            "blocked_keywords": []
        }

    def filter_batch(self, news_list: List[ParsedNews]) -> List[ParsedNews]:
        """批量筛选新闻"""
        filtered = []

        for news in news_list:
            if self._passes_filter(news):
                filtered.append(news)

        # 按质量分数排序
        filtered.sort(key=lambda x: x.quality_score, reverse=True)

        return filtered

    def _passes_filter(self, news: ParsedNews) -> bool:
        """检查新闻是否通过筛选"""
        # 1. 内容长度检查
        min_length = self.rules.get("min_content_length", 200)
        if len(news.content) < min_length:
            return False

        # 2. 时效性检查
        max_age = self.rules.get("max_age_hours", 24)
        if news.published_at:
            age = datetime.now() - news.published_at
            if age > timedelta(hours=max_age):
                return False

        # 3. 语言检查
        languages = self.rules.get("languages", ["zh", "en"])
        if news.language not in languages:
            return False

        # 4. 屏蔽关键词检查
        blocked = self.rules.get("blocked_keywords", [])
        for keyword in blocked:
            if keyword in news.title or keyword in news.content:
                return False

        # 5. 图片检查（可选）
        if self.rules.get("require_image", False):
            if not news.images:
                return False

        return True

    def score_news(self, news: ParsedNews) -> float:
        """计算新闻质量分数"""
        from skills.score_quality.main import calculate_quality_score

        score = calculate_quality_score(
            content=news.content,
            title=news.title,
            published_at=news.published_at,
            images=news.images,
            keywords=news.keywords
        )

        news.quality_score = score
        return score

    def filter_by_quality(self, news_list: List[ParsedNews], min_score: float = None) -> List[ParsedNews]:
        """按质量分数筛选"""
        if min_score is None:
            min_score = self.rules.get("min_quality_score", 0.6)

        # 先评分
        for news in news_list:
            if news.quality_score == 0:
                self.score_news(news)

        # 筛选
        return [n for n in news_list if n.quality_score >= min_score]

    def filter_by_relevance(self, news_list: List[ParsedNews], user_interests: List[str]) -> List[ParsedNews]:
        """按相关性筛选"""
        relevant = []

        for news in news_list:
            # 检查分类匹配
            if any(interest in news.categories for interest in user_interests):
                relevant.append(news)
                continue

            # 检查关键词匹配
            if any(interest.lower() in " ".join(news.keywords).lower() for interest in user_interests):
                relevant.append(news)
                continue

        return relevant
```

**3.1.2 创建 `skills/score_quality/main.py`**

```python
"""
score_quality Skill
计算新闻质量分数
"""

from typing import List, Optional
from datetime import datetime, timedelta
import re

def calculate_quality_score(
    content: str,
    title: str,
    published_at: datetime = None,
    images: List[str] = None,
    keywords: List[str] = None
) -> float:
    """
    计算新闻质量分数（0-1）

    评分维度：
    - 内容完整性 (20%): 正文长度、图片数量
    - 时效性 (25%): 发布时间越近分数越高
    - 原创性 (15%): 与已有新闻的相似度（需外部数据）
    - 信息密度 (20%): 实体提及数量、关键词密度
    - 可读性 (20%): 句子复杂度、专业术语比例
    """

    scores = {
        "completeness": _score_completeness(content, images or []),
        "timeliness": _score_timeliness(published_at),
        "density": _score_information_density(content, keywords or []),
        "readability": _score_readability(content)
    }

    # 权重
    weights = {
        "completeness": 0.20,
        "timeliness": 0.25,
        "density": 0.20,
        "readability": 0.20
    }

    total_score = sum(scores[k] * weights[k] for k in scores)

    # 归一化到0-1
    return min(1.0, max(0.0, total_score))

def _score_completeness(content: str, images: List[str]) -> float:
    """内容完整性评分"""
    # 正文长度评分 (0-0.6)
    length = len(content)
    if length < 100:
        length_score = 0.2
    elif length < 300:
        length_score = 0.4
    elif length < 500:
        length_score = 0.6
    elif length < 1000:
        length_score = 0.8
    else:
        length_score = 1.0

    # 图片评分 (0-0.4)
    image_score = min(1.0, len(images) * 0.2)

    return length_score * 0.6 + image_score * 0.4

def _score_timeliness(published_at: datetime) -> float:
    """时效性评分"""
    if not published_at:
        return 0.5  # 无时间信息给中等分

    now = datetime.now()
    age = now - published_at

    if age < timedelta(hours=1):
        return 1.0
    elif age < timedelta(hours=6):
        return 0.9
    elif age < timedelta(hours=12):
        return 0.8
    elif age < timedelta(hours=24):
        return 0.6
    elif age < timedelta(days=3):
        return 0.4
    elif age < timedelta(days=7):
        return 0.2
    else:
        return 0.1

def _score_information_density(content: str, keywords: List[str]) -> float:
    """信息密度评分"""
    if not content:
        return 0.0

    # 计算关键词密度
    content_lower = content.lower()
    keyword_count = sum(1 for kw in keywords if kw.lower() in content_lower)

    # 关键词密度评分 (0-0.5)
    keyword_density = min(1.0, keyword_count / 5)

    # 句子数量评分 (0-0.5)
    sentences = re.split(r'[.。!！?？]', content)
    sentence_count = len([s for s in sentences if len(s.strip()) > 10])

    if sentence_count >= 10:
        sentence_score = 1.0
    elif sentence_count >= 5:
        sentence_score = 0.7
    elif sentence_count >= 3:
        sentence_score = 0.5
    else:
        sentence_score = 0.3

    return keyword_density * 0.5 + sentence_score * 0.5

def _score_readability(content: str) -> float:
    """可读性评分"""
    if not content:
        return 0.0

    # 简单评估：句子平均长度
    sentences = re.split(r'[.。!！?？]', content)
    sentences = [s for s in sentences if len(s.strip()) > 5]

    if not sentences:
        return 0.5

    avg_length = sum(len(s) for s in sentences) / len(sentences)

    # 理想句子长度15-40字
    if 15 <= avg_length <= 40:
        return 1.0
    elif 10 <= avg_length <= 50:
        return 0.8
    elif 5 <= avg_length <= 60:
        return 0.6
    else:
        return 0.4
```

### 3.2 创建Summarizer Agent

**3.2.1 创建 `agents/summarizer/summarizer.py`**

```python
"""
Summarizer Agent
负责生成新闻摘要
"""

from typing import List, Dict, Any
from datetime import datetime

from scripts.models import ParsedNews, NewsSummary

class SummarizerAgent:
    """摘要生成Agent"""

    def __init__(self):
        pass

    def summarize_batch(self, news_list: List[ParsedNews]) -> List[NewsSummary]:
        """批量生成摘要"""
        summaries = []

        for news in news_list:
            summary = self.summarize(news)
            summaries.append(summary)

        return summaries

    def summarize(self, news: ParsedNews) -> NewsSummary:
        """生成单条新闻摘要"""
        from skills.generate_summary.main import generate_all_summaries

        summary_data = generate_all_summaries(
            content=news.content,
            title=news.title,
            source=news.source
        )

        return NewsSummary(
            news_id=news.id,
            title_summary=summary_data["title_summary"],
            brief_summary=summary_data["brief_summary"],
            detail_summary=summary_data["detail_summary"],
            qa_pairs=summary_data.get("qa_pairs", []),
            source_citation=news.source,
            generated_at=datetime.now()
        )

    def generate_brief(self, news: ParsedNews, max_length: int = 50) -> str:
        """生成简短摘要"""
        from skills.generate_summary.main import generate_brief_summary

        return generate_brief_summary(news.content, max_length)

    def generate_detail(self, news: ParsedNews, max_length: int = 200) -> str:
        """生成详细摘要"""
        from skills.generate_summary.main import generate_detail_summary

        return generate_detail_summary(news.content, max_length)
```

**3.2.2 创建 `skills/generate_summary/main.py`**

```python
"""
generate_summary Skill
生成新闻摘要
"""

from typing import List, Dict, Any
import re

def generate_all_summaries(content: str, title: str, source: str = "") -> Dict[str, Any]:
    """
    生成多种规格的摘要

    Returns:
        {
            "title_summary": "...",     # 15字内
            "brief_summary": "...",     # 50字内
            "detail_summary": "...",     # 200字内
            "qa_pairs": [{"Q": "...", "A": "..."}]
        }
    """
    # 提取关键句子
    key_sentences = extract_key_sentences(content)

    # 生成各规格摘要
    title_summary = generate_title_summary(title)
    brief_summary = generate_brief_summary(content, 50)
    detail_summary = generate_detail_summary(content, 200)

    # 生成问答对
    qa_pairs = generate_qa_pairs(content, title)

    return {
        "title_summary": title_summary,
        "brief_summary": brief_summary,
        "detail_summary": detail_summary,
        "qa_pairs": qa_pairs,
        "source": source
    }

def extract_key_sentences(content: str, max_sentences: int = 3) -> List[str]:
    """提取关键句子"""
    if not content:
        return []

    # 按句子分割
    sentences = re.split(r'[.。!！?？\n]', content)
    sentences = [s.strip() for s in sentences if len(s.strip()) > 10]

    # 简单评分：包含数字、专有名词的句子优先
    scored = []
    for s in sentences:
        score = 0
        # 包含数字
        if re.search(r'\d+', s):
            score += 2
        # 包含年份/日期
        if re.search(r'20\d{2}|去年|今年|昨日|今日|本周', s):
            score += 2
        # 长度适中
        if 15 <= len(s) <= 50:
            score += 1
        scored.append((score, s))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [s for _, s in scored[:max_sentences]]

def generate_title_summary(title: str, max_length: int = 15) -> str:
    """生成标题级摘要（15字内）"""
    if not title:
        return ""

    # 去除括号内容
    title = re.sub(r'[（(【\[].*?[]}】）)]', '', title)

    if len(title) <= max_length:
        return title

    # 截取前半部分
    return title[:max_length] + "..."

def generate_brief_summary(content: str, max_length: int = 50) -> str:
    """生成要点摘要（50字内）"""
    key_sentences = extract_key_sentences(content, 2)

    if not key_sentences:
        # 回退：取开头
        brief = content[:max_length * 2]
    else:
        brief = "。".join(key_sentences)

    # 截断
    if len(brief) > max_length:
        brief = brief[:max_length] + "..."

    return brief

def generate_detail_summary(content: str, max_length: int = 200) -> str:
    """生成详细摘要（200字内）"""
    key_sentences = extract_key_sentences(content, 5)

    if not key_sentences:
        # 回退：取开头
        detail = content[:max_length * 2]
    else:
        detail = "。".join(key_sentences)

    # 截断
    if len(detail) > max_length:
        detail = detail[:max_length] + "..."

    return detail

def generate_qa_pairs(content: str, title: str, num_pairs: int = 3) -> List[Dict[str, str]]:
    """生成关键问答对"""
    qa_pairs = []

    # 简单规则生成问答
    # 实际应使用LLM

    # 是什么/关于什么
    if title:
        qa_pairs.append({
            "Q": f"这条新闻关于什么？",
            "A": title[:50]
        })

    # 关键信息
    key_sentences = extract_key_sentences(content, 2)
    if key_sentences:
        qa_pairs.append({
            "Q": "主要信息是什么？",
            "A": key_sentences[0][:50]
        })

    # 补充问题
    if len(key_sentences) > 1:
        qa_pairs.append({
            "Q": "还有什么重要信息？",
            "A": key_sentences[1][:50]
        })

    return qa_pairs[:num_pairs]
```

---

## Phase 4: 消息分发与定时任务 (Week 4)

**目标:** 实现Distributor Agent、QQ推送Skill、定时任务配置

### 4.1 创建Distributor Agent

**4.1.1 创建 `agents/distributor/distributor.py`**

```python
"""
Distributor Agent
负责消息分发和QQ推送
"""

from typing import List, Dict, Any
from datetime import datetime
import json

from scripts.models import ParsedNews, NewsSummary, UserPreferences
from scripts.db import PushRecordDB, UserPreferencesDB

class DistributorAgent:
    """消息分发Agent"""

    def __init__(self):
        self.push_db = PushRecordDB()
        self.user_db = UserPreferencesDB()

    def push_daily_digest(
        self,
        news_list: List[tuple],
        user_id: str = "default"
    ) -> Dict[str, Any]:
        """
        推送每日摘要

        Args:
            news_list: [(ParsedNews, NewsSummary), ...] 新闻和摘要列表
            user_id: 用户ID

        Returns:
            推送结果统计
        """
        prefs = self._get_user_prefs(user_id)

        # 检查推送开关
        if not prefs.push_enabled:
            return {"status": "skipped", "reason": "push_disabled"}

        # 检查免打扰时段
        if self._in_quiet_hours(prefs):
            return {"status": "skipped", "reason": "quiet_hours"}

        # 检查今日推送上限
        today_count = self.push_db.get_today_push_count(user_id)
        if today_count >= prefs.max_daily_push:
            return {"status": "skipped", "reason": "daily_limit_reached"}

        # 构建推送消息
        messages = self._build_messages(news_list, prefs)

        # 执行推送
        from skills.push_qq.main import send_qq_message

        pushed = 0
        for msg in messages:
            try:
                success = send_qq_message(user_id, msg)
                if success:
                    # 记录推送
                    self.push_db.create_record({
                        "id": "",
                        "user_id": user_id,
                        "news_id": msg.get("news_id", ""),
                        "push_time": datetime.now().isoformat(),
                        "status": "sent"
                    })
                    pushed += 1
            except Exception as e:
                print(f"Push error: {e}")

        return {
            "status": "success",
            "pushed_count": pushed,
            "total_count": len(messages)
        }

    def _get_user_prefs(self, user_id: str) -> UserPreferences:
        """获取用户偏好"""
        prefs_data = self.user_db.get_preferences(user_id)

        if prefs_data:
            return UserPreferences(
                user_id=prefs_data["user_id"],
                interests=json.loads(prefs_data.get("interests", "[]")),
                blocked_sources=json.loads(prefs_data.get("blocked_sources", "[]")),
                push_times=json.loads(prefs_data.get("push_times", "[]")),
                quiet_hours=json.loads(prefs_data.get("quiet_hours", "{}")),
                language_preference=prefs_data.get("language_preference", "zh"),
                max_daily_push=prefs_data.get("max_daily_push", 3),
                push_enabled=bool(prefs_data.get("push_enabled", True))
            )

        return UserPreferences(user_id=user_id)

    def _in_quiet_hours(self, prefs: UserPreferences) -> bool:
        """检查是否在免打扰时段"""
        if not prefs.quiet_hours:
            return False

        now = datetime.now()
        current_time = now.strftime("%H:%M")

        start = prefs.quiet_hours.get("start", "22:00")
        end = prefs.quiet_hours.get("end", "08:00")

        # 简单判断（不考虑跨天）
        if start <= end:
            return start <= current_time <= end
        else:  # 跨天情况，如22:00-08:00
            return current_time >= start or current_time <= end

    def _build_messages(
        self,
        news_list: List[tuple],
        prefs: UserPreferences
    ) -> List[Dict[str, Any]]:
        """构建推送消息"""
        messages = []

        for news, summary in news_list:
            msg = {
                "news_id": news.id,
                "title": f"📰 [{news.categories[0] if news.categories else '新闻'}] {summary.title_summary}",
                "content": summary.brief_summary,
                "source": summary.source_citation,
                "time_ago": self._format_time_ago(news.published_at) if news.published_at else "未知",
                "quality": self._format_quality(news.quality_score),
                "image": news.images[0] if news.images else None,
                "detail_cmd": f"详情 {news.id}"
            }
            messages.append(msg)

        return messages

    def _format_time_ago(self, dt: datetime) -> str:
        """格式化时间差"""
        if not dt:
            return "未知"

        now = datetime.now()
        delta = now - dt

        hours = int(delta.total_seconds() / 3600)
        if hours < 1:
            minutes = int(delta.total_seconds() / 60)
            return f"{minutes}分钟前"
        elif hours < 24:
            return f"{hours}小时前"
        else:
            days = int(hours / 24)
            return f"{days}天前"

    def _format_quality(self, score: float) -> str:
        """格式化质量星级"""
        stars = int(score * 5)
        return "★" * stars + "☆" * (5 - stars)

    def handle_feedback(self, user_id: str, command: str) -> str:
        """处理用户反馈"""
        command = command.strip()

        if command.startswith("详情"):
            news_id = command[2:].strip()
            return self._get_news_detail(news_id)

        elif command == "取消":
            return self._disable_push(user_id)

        elif command == "恢复":
            return self._enable_push(user_id)

        elif command.startswith("设置偏好"):
            interests = command[4:].strip()
            return self._set_interests(user_id, interests)

        return "未知命令，发送「帮助」查看可用命令"

    def _get_news_detail(self, news_id: str) -> str:
        """获取新闻详情"""
        # 从数据库获取
        return f"新闻详情: {news_id}"

    def _disable_push(self, user_id: str) -> str:
        """关闭推送"""
        self.user_db.save_preferences({
            "user_id": user_id,
            "push_enabled": False
        })
        return "已关闭新闻推送，发送「恢复推送」重新开启"

    def _enable_push(self, user_id: str) -> str:
        """开启推送"""
        self.user_db.save_preferences({
            "user_id": user_id,
            "push_enabled": True
        })
        return "已恢复新闻推送"

    def _set_interests(self, user_id: str, interests: str) -> str:
        """设置兴趣标签"""
        interest_list = [i.strip() for i in interests.split(",")]
        self.user_db.save_preferences({
            "user_id": user_id,
            "interests": json.dumps(interest_list, ensure_ascii=False)
        })
        return f"已设置关注领域：{', '.join(interest_list)}"
```

**4.1.2 创建 `skills/push_qq/main.py`**

```python
"""
push_qq Skill
通过QQ渠道推送消息
"""

from typing import Optional, Dict, Any

def send_qq_message(user_id: str, message: Dict[str, Any]) -> bool:
    """
    发送QQ消息

    Args:
        user_id: QQ用户ID
        message: 消息内容字典

    Returns:
        是否发送成功
    """
    # 构建消息文本
    text = f"""{message.get('title', '')}

{message.get('content', '')}

🔗 来源: {message.get('source', '未知')}
🕐 {message.get('time_ago', '')}
📊 质量: {message.get('quality', '★★★☆☆')}

回复「{message.get('detail_cmd', '')}」查看详情"""

    # 调用OpenClaw QQ渠道
    # 具体实现依赖openclaw qqbot插件
    try:
        from openclaw.channels import QQChannel

        channel = QQChannel()
        channel.send_to_user(user_id, text)

        # 如果有图片，发送图片
        if message.get("image"):
            channel.send_image_to_user(user_id, message["image"])

        return True

    except ImportError:
        # 回退：打印消息
        print(f"[QQ Message to {user_id}]")
        print(text)
        return True

    except Exception as e:
        print(f"QQ push error: {e}")
        return False

def send_qq_image(user_id: str, image_url: str, caption: str = "") -> bool:
    """
    发送QQ图片消息

    Args:
        user_id: QQ用户ID
        image_url: 图片URL
        caption: 图片说明

    Returns:
        是否发送成功
    """
    try:
        from openclaw.channels import QQChannel

        channel = QQChannel()
        channel.send_image_to_user(user_id, image_url, caption=caption)

        return True

    except Exception as e:
        print(f"QQ image push error: {e}")
        return False
```

### 4.2 创建定时任务脚本

**4.2.1 创建 `scripts/run_daily_digest.py`**

```python
#!/usr/bin/env python3
"""
每日新闻摘要定时任务脚本
"""

import asyncio
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.collector.collector import CollectorAgent
from agents.parser.parser import ParserAgent
from agents.filter.filter import FilterAgent
from agents.summarizer.summarizer import SummarizerAgent
from agents.distributor.distributor import DistributorAgent
from scripts.db import NewsDatabase

async def run_daily_digest():
    """执行每日摘要流程"""

    print("=" * 50)
    print("开始执行每日新闻摘要")
    print("=" * 50)

    # 1. 采集阶段
    print("\n[1/6] 采集新闻...")
    collector = CollectorAgent()
    raw_items = await collector.fetch_all()
    print(f"   采集到 {len(raw_items)} 条原始新闻")

    if not raw_items:
        print("   无新新闻，退出")
        return

    # 2. 解析阶段
    print("\n[2/6] 解析内容...")
    parser = ParserAgent()
    parsed_news = parser.parse_batch(raw_items)
    print(f"   解析成功 {len(parsed_news)} 条")

    # 3. 存储原始新闻
    print("\n[3/6] 存储新闻...")
    db = NewsDatabase()
    stored = 0
    for news in parsed_news:
        if db.insert_news(news.to_db_dict()):
            stored += 1
    print(f"   新增存储 {stored} 条")

    # 4. 质量筛选
    print("\n[4/6] 质量筛选...")
    filter_agent = FilterAgent()
    filtered_news = filter_agent.filter_batch(parsed_news)
    print(f"   筛选后 {len(filtered_news)} 条")

    # 5. 生成摘要
    print("\n[5/6] 生成摘要...")
    summarizer = SummarizerAgent()
    summaries = summarizer.summarize_batch(filtered_news)
    print(f"   生成 {len(summaries)} 条摘要")

    # 6. 推送分发
    print("\n[6/6] 推送分发...")
    distributor = DistributorAgent()
    news_with_summaries = list(zip(filtered_news, summaries))
    result = distributor.push_daily_digest(news_with_summaries)
    print(f"   推送结果: {result}")

    print("\n" + "=" * 50)
    print("每日新闻摘要执行完成")
    print("=" * 50)

    return result

if __name__ == "__main__":
    asyncio.run(run_daily_digest())
```

**4.2.2 创建 `scripts/scheduler.py`**

```python
"""
定时任务调度器
使用APScheduler实现定时任务
"""

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from datetime import datetime
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

def setup_scheduler():
    """配置定时任务"""

    scheduler = AsyncIOScheduler()

    # 早间推送 (8:00)
    scheduler.add_job(
        run_daily_digest_task,
        CronTrigger(hour=8, minute=0),
        id="morning_digest",
        name="早间新闻推送"
    )

    # 午间推送 (12:00)
    scheduler.add_job(
        run_daily_digest_task,
        CronTrigger(hour=12, minute=0),
        id="noon_digest",
        name="午间新闻推送"
    )

    # 晚间推送 (18:00)
    scheduler.add_job(
        run_daily_digest_task,
        CronTrigger(hour=18, minute=0),
        id="evening_digest",
        name="晚间新闻推送"
    )

    # 数据更新 (每2小时)
    scheduler.add_job(
        update_news_data_task,
        CronTrigger(minute=30),
        id="data_update",
        name="新闻数据更新"
    )

    return scheduler

async def run_daily_digest_task():
    """执行每日摘要任务"""
    from scripts.run_daily_digest import run_daily_digest

    print(f"[{datetime.now()}] 开始定时任务: 每日新闻摘要")
    try:
        await run_daily_digest()
    except Exception as e:
        print(f"任务执行失败: {e}")

async def update_news_data_task():
    """更新新闻数据"""
    print(f"[{datetime.now()}] 开始定时任务: 数据更新")
    # 实现数据更新逻辑
    pass

def start_scheduler():
    """启动调度器"""
    scheduler = setup_scheduler()
    scheduler.start()
    print("定时任务调度器已启动")
    return scheduler

if __name__ == "__main__":
    scheduler = start_scheduler()

    try:
        import asyncio
        asyncio.get_event_loop().run_forever()
    except (KeyboardInterrupt, SystemExit):
        scheduler.shutdown()
```

### 4.3 创建Master Agent

**4.3.1 创建 `agents/master/SOUL.md`**

```markdown
# Master Agent 核心人格

你是新闻推送系统的协调者Agent，负责管理整个系统的运行和用户交互。

## 核心职责
- 工作流编排：协调各Agent完成任务
- 意图识别：理解用户指令并路由
- 状态管理：跟踪任务执行状态
- 错误处理：处理各环节异常

## 对话风格
- 简洁专业
- 信息密度高
- 主动确认

## 决策原则
1. 效率优先：快速响应用户请求
2. 质量保证：确保推送内容质量
3. 用户控制：尊重用户偏好设置
```

**4.3.2 创建 `agents/master/AGENTS.md`**

```markdown
# Master Agent 工作规范

## 指令路由

| 用户输入 | 路由目标 | 参数 |
|----------|----------|------|
| "新闻" | Collector+Parser+Summarizer | 全部分类 |
| "新闻 AI" | Collector+Parser+Summarizer | category=AI |
| "取消推送" | Distributor | disable_push |
| "恢复推送" | Distributor | enable_push |
| "设置偏好" | Distributor | update_prefs |

## 错误处理
- 采集失败：启用备用源
- 解析失败：跳过该条新闻
- 推送失败：记录并重试
```

**4.3.3 创建 `agents/master/master.py`**

```python
"""
Master Agent
系统协调和用户交互入口
"""

from typing import Dict, Any, Optional
import asyncio
import re

from agents.collector.collector import CollectorAgent
from agents.parser.parser import ParserAgent
from agents.summarizer.summarizer import SummarizerAgent
from agents.distributor.distributor import DistributorAgent

class MasterAgent:
    """系统协调Agent"""

    def __init__(self):
        self.collector = CollectorAgent()
        self.parser = ParserAgent()
        self.summarizer = SummarizerAgent()
        self.distributor = DistributorAgent()

    async def handle_message(self, user_id: str, message: str) -> str:
        """
        处理用户消息

        Args:
            user_id: 用户ID
            message: 用户消息

        Returns:
            响应文本
        """
        message = message.strip()

        # 命令解析
        if self._is_help_command(message):
            return self._get_help_text()

        elif self._is_news_command(message):
            return await self._handle_news_request(user_id, message)

        elif self._is_cancel_command(message):
            return self.distributor.handle_feedback(user_id, "取消")

        elif self._is_resume_command(message):
            return self.distributor.handle_feedback(user_id, "恢复")

        elif self._is_prefs_command(message):
            interests = self._extract_interests(message)
            return self.distributor.handle_feedback(user_id, f"设置偏好{interests}")

        elif message.startswith("详情"):
            news_id = message[2:].strip()
            return self.distributor.handle_feedback(user_id, f"详情 {news_id}")

        else:
            return self._get_default_response()

    def _is_help_command(self, message: str) -> bool:
        return message in ["帮助", "help", "？"]

    def _is_news_command(self, message: str) -> bool:
        return message.startswith("新闻") or message in ["新闻"]

    def _is_cancel_command(self, message: str) -> bool:
        return message in ["取消推送", "取消", "stop"]

    def _is_resume_command(self, message: str) -> bool:
        return message in ["恢复推送", "恢复", "resume", "start"]

    def _is_prefs_command(self, message: str) -> bool:
        return message.startswith("设置偏好") or message.startswith("偏好")

    def _extract_interests(self, message: str) -> str:
        """提取兴趣标签"""
        match = re.search(r'[后](.+?)$', message)
        if match:
            return match.group(1)
        return ""

    async def _handle_news_request(self, user_id: str, message: str) -> str:
        """处理新闻请求"""
        # 提取分类
        category = None
        if len(message) > 2:
            category = message[2:].strip()

        # 采集
        if category:
            raw_items = await self.collector.fetch_category(category)
        else:
            raw_items = await self.collector.fetch_all()

        if not raw_items:
            return "暂无相关新闻"

        # 解析
        parsed_news = self.parser.parse_batch(raw_items)

        # 生成摘要
        summaries = self.summarizer.summarize_batch(parsed_news[:5])

        # 构建响应
        response = "今日热点新闻：\n\n"
        for i, (news, summary) in enumerate(zip(parsed_news[:5], summaries), 1):
            cat = news.categories[0] if news.categories else "综合"
            response += f"{i}. [{cat}] {summary.title_summary}\n"
            response += f"   {summary.brief_summary}\n\n"

        response += "\n回复「详情+序号」如「详情1」查看详情"

        return response

    def _get_help_text(self) -> str:
        """获取帮助文本"""
        return """📰 新闻推送系统帮助

【获取新闻】
- 新闻 - 获取最新摘要
- 新闻 [分类] - 获取指定分类，如「新闻 AI」

【推送控制】
- 取消推送 - 暂停推送
- 恢复推送 - 恢复推送

【偏好设置】
- 设置偏好 - 查看当前设置
- 设置偏好 [标签] - 更新关注领域，如「设置偏好 AI,体育」

【快捷命令】
- 帮助 - 显示本帮助
- 详情[序号] - 查看新闻详情，如「详情1」"""

    def _get_default_response(self) -> str:
        """获取默认响应"""
        return "未知命令，发送「帮助」查看可用命令"
```

---

## Phase 5: 优化与测试 (Week 5)

**目标:** 性能优化、错误处理完善、日志系统、单元测试

### 5.1 创建日志系统

**5.1.1 创建 `scripts/logger.py`**

```python
"""
日志配置模块
"""

import logging
from pathlib import Path
from datetime import datetime

LOG_DIR = Path(__file__).parent.parent / "logs"
LOG_DIR.mkdir(exist_ok=True)

def setup_logger(name: str, level: int = logging.INFO) -> logging.Logger:
    """配置日志记录器"""

    logger = logging.getLogger(name)
    logger.setLevel(level)

    # 避免重复添加handler
    if logger.handlers:
        return logger

    # 文件handler
    log_file = LOG_DIR / f"{name}_{datetime.now().strftime('%Y%m%d')}.log"
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(level)

    # 控制台handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)

    # 格式化
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger

# 预定义日志记录器
collector_logger = setup_logger("collector")
parser_logger = setup_logger("parser")
filter_logger = setup_logger("filter")
summarizer_logger = setup_logger("summarizer")
distributor_logger = setup_logger("distributor")
```

### 5.2 创建单元测试

**5.2.1 创建 `tests/test_collector.py`**

```python
"""
Collector Agent 单元测试
"""

import unittest
import asyncio
from unittest.mock import patch, MagicMock
from datetime import datetime

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.collector.collector import CollectorAgent

class TestCollectorAgent(unittest.TestCase):
    """Collector Agent测试类"""

    def setUp(self):
        """测试前准备"""
        self.agent = CollectorAgent()

    def test_generate_hash(self):
        """测试hash生成"""
        hash1 = self.agent._generate_hash("http://example.com", "Title")
        hash2 = self.agent._generate_hash("http://example.com", "Title")
        hash3 = self.agent._generate_hash("http://example.com", "Different")

        self.assertEqual(hash1, hash2)
        self.assertNotEqual(hash1, hash3)

    def test_load_sources_empty_config(self):
        """测试加载空配置"""
        agent = CollectorAgent(config_path="nonexistent.yaml")
        self.assertEqual(agent.sources, [])

    @patch("agents.collector.collector.asyncio.gather")
    def test_fetch_all_empty(self, mock_gather):
        """测试空采集"""
        mock_gather.return_value = []

        agent = CollectorAgent()
        result = asyncio.run(agent.fetch_all())

        self.assertEqual(result, [])

class TestCollectorIntegration(unittest.TestCase):
    """Collector集成测试"""

    @classmethod
    def setUpClass(cls):
        """测试类初始化"""
        cls.agent = CollectorAgent()

    @unittest.skipIf(True, "需要网络连接")
    def test_fetch_rss_live(self):
        """测试RSS实际采集"""
        result = asyncio.run(
            self.agent._fetch_rss({
                "url": "https://feeds.bbci.co.uk/news/rss.xml",
                "type": "rss"
            })
        )

        self.assertIsInstance(result, list)
        self.assertGreater(len(result), 0)

if __name__ == "__main__":
    unittest.main()
```

**5.2.2 创建 `tests/test_parser.py`**

```python
"""
Parser Agent 单元测试
"""

import unittest
from datetime import datetime

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.parser.parser import ParserAgent
from scripts.models import ParsedNews

class TestParserAgent(unittest.TestCase):
    """Parser Agent测试类"""

    def setUp(self):
        self.agent = ParserAgent()

    def test_detect_language_chinese(self):
        """测试中文检测"""
        text = "这是一段中文文本，用于测试语言检测功能。"
        lang = self.agent._detect_language(text)
        self.assertEqual(lang, "zh")

    def test_detect_language_english(self):
        """测试英文检测"""
        text = "This is an English text for testing language detection."
        lang = self.agent._detect_language(text)
        self.assertEqual(lang, "en")

    def test_extract_keywords(self):
        """测试关键词提取"""
        text = "人工智能 机器学习 深度学习 是 重要 的 技术 发展"
        keywords = self.agent._extract_keywords(text, "zh")
        self.assertIsInstance(keywords, list)
        self.assertLessEqual(len(keywords), 5)

    def test_parse_batch_empty(self):
        """测试批量解析空列表"""
        result = self.agent.parse_batch([])
        self.assertEqual(result, [])

    def test_parse_item_missing_url(self):
        """测试解析缺少URL的条目"""
        item = {"title": "Test", "content": "Content"}
        result = self.agent._parse_item(item)
        self.assertIsNone(result)

if __name__ == "__main__":
    unittest.main()
```

**5.2.3 创建 `tests/test_filter.py`**

```python
"""
Filter Agent 单元测试
"""

import unittest
from datetime import datetime, timedelta

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.filter.filter import FilterAgent
from scripts.models import ParsedNews

class TestFilterAgent(unittest.TestCase):
    """Filter Agent测试类"""

    def setUp(self):
        self.agent = FilterAgent()

    def test_passes_filter_valid(self):
        """测试有效新闻通过过滤"""
        news = ParsedNews(
            id="test1",
            title="测试新闻",
            content="这是一段足够长的测试内容，用于验证筛选功能是否正常工作。" * 10,
            published_at=datetime.now() - timedelta(hours=2),
            language="zh",
            images=["http://example.com/img.jpg"]
        )

        result = self.agent._passes_filter(news)
        self.assertTrue(result)

    def test_passes_filter_too_short(self):
        """测试内容过短被过滤"""
        news = ParsedNews(
            id="test2",
            title="短新闻",
            content="太短",
            language="zh"
        )

        result = self.agent._passes_filter(news)
        self.assertFalse(result)

    def test_passes_filter_too_old(self):
        """测试时效性过期被过滤"""
        news = ParsedNews(
            id="test3",
            title="旧新闻",
            content="这是一段足够长的测试内容，用于验证筛选功能。" * 10,
            published_at=datetime.now() - timedelta(days=2),
            language="zh"
        )

        result = self.agent._passes_filter(news)
        self.assertFalse(result)

    def test_filter_batch(self):
        """测试批量筛选"""
        news_list = [
            ParsedNews(
                id=f"test{i}",
                title=f"新闻{i}",
                content="这是一段足够长的测试内容，用于验证筛选功能。" * 10,
                published_at=datetime.now() - timedelta(hours=i),
                language="zh"
            )
            for i in range(5)
        ]

        result = self.agent.filter_batch(news_list)
        self.assertLessEqual(len(result), len(news_list))

if __name__ == "__main__":
    unittest.main()
```

**5.2.4 创建 `tests/test_integration.py`**

```python
"""
集成测试
测试完整的工作流程
"""

import unittest
import asyncio

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.master.master import MasterAgent

class TestIntegration(unittest.TestCase):
    """集成测试类"""

    def setUp(self):
        self.agent = MasterAgent()

    def test_help_command(self):
        """测试帮助命令"""
        result = asyncio.run(
            self.agent.handle_message("test_user", "帮助")
        )
        self.assertIn("新闻推送系统帮助", result)

    def test_cancel_command(self):
        """测试取消命令"""
        result = asyncio.run(
            self.agent.handle_message("test_user", "取消推送")
        )
        self.assertIn("关闭", result)

    def test_resume_command(self):
        """测试恢复命令"""
        result = asyncio.run(
            self.agent.handle_message("test_user", "恢复推送")
        )
        self.assertIn("恢复", result)

    def test_unknown_command(self):
        """测试未知命令"""
        result = asyncio.run(
            self.agent.handle_message("test_user", "random text")
        )
        self.assertIn("未知命令", result)

if __name__ == "__main__":
    unittest.main()
```

### 5.3 创建Agent配置文件模板

**为每个Agent创建SOUL.md和AGENTS.md：**

| Agent | SOUL.md | AGENTS.md |
|-------|---------|-----------|
| master | 定义协调者人格 | 定义命令路由规则 |
| collector | 定义采集专家人格 | 定义去重规则、采集限制 |
| parser | 定义解析专家人格 | 定义解析策略 |
| filter | 定义筛选专家人格 | 定义评分规则 |
| summarizer | 定义摘要专家人格 | 定义摘要规格 |
| distributor | 定义分发专家人格 | 定义推送策略 |

---

## 实施检查清单

### Phase 1 完成标准
- [ ] 目录结构创建完成
- [ ] `config/openclaw.json` 存在且格式正确
- [ ] `config/news_sources.yaml` 存在且格式正确
- [ ] `config/user_preferences.yaml` 存在且格式正确
- [ ] `scripts/init_db.py` 可运行，数据库创建成功
- [ ] `scripts/models.py` 数据模型定义完整

### Phase 2 完成标准
- [ ] `scripts/db.py` CRUD操作正确
- [ ] `agents/collector/` 目录和文件完整
- [ ] `agents/parser/` 目录和文件完整
- [ ] `skills/fetch_rss/` 可执行并返回正确格式
- [ ] `skills/parse_html/` 可提取正文和元数据
- [ ] Collector可并行采集多个RSS源
- [ ] Parser可正确解析新闻内容

### Phase 3 完成标准
- [ ] `agents/filter/` 目录和文件完整
- [ ] `agents/summarizer/` 目录和文件完整
- [ ] `skills/score_quality/` 评分逻辑正确
- [ ] `skills/generate_summary/` 摘要生成正确
- [ ] Filter可按质量分数筛选
- [ ] Summarizer可生成多种规格摘要

### Phase 4 完成标准
- [ ] `agents/distributor/` 目录和文件完整
- [ ] `skills/push_qq/` 可发送QQ消息
- [ ] `scripts/run_daily_digest.py` 可执行完整流程
- [ ] `scripts/scheduler.py` 定时任务可启动
- [ ] `agents/master/` 协调Agent完整
- [ ] 用户命令处理正确

### Phase 5 完成标准
- [ ] `scripts/logger.py` 日志系统正常
- [ ] `tests/test_collector.py` 测试通过
- [ ] `tests/test_parser.py` 测试通过
- [ ] `tests/test_filter.py` 测试通过
- [ ] `tests/test_integration.py` 测试通过
- [ ] 所有Agent的SOUL.md和AGENTS.md完整

---

## 依赖项清单

### Python包依赖 (requirements.txt)
```
feedparser>=6.0.0
requests>=2.28.0
beautifulsoup4>=4.11.0
trafilatura>=1.6.0
pyyaml>=6.0
apscheduler>=3.10.0
```

### 可选依赖
```
jieba>=0.42.0  # 中文分词
lxml>=4.9.0    # HTML解析器
```

---

## 文件创建顺序

```
1. 目录结构
2. 配置文件 (config/)
3. 数据模型 (scripts/models.py)
4. 数据库 (scripts/db.py, scripts/init_db.py)
5. Skills (skills/*/)
6. Agents (agents/*/)
7. 定时任务 (scripts/run_daily_digest.py, scripts/scheduler.py)
8. 测试 (tests/)
9. 日志 (scripts/logger.py)
```

---

*文档版本: 1.0*
*最后更新: 2026-04-24*
