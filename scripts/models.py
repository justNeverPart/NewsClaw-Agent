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

    def to_simple_dict(self) -> Dict[str, Any]:
        """转换为简化字典（用于API响应）"""
        return {
            "id": self.id,
            "title": self.title,
            "brief_summary": self.summary[:100] + "..." if len(self.summary) > 100 else self.summary,
            "source": self.source,
            "source_url": self.source_url,
            "published_at": self.published_at.isoformat() if self.published_at else None,
            "categories": self.categories,
            "language": self.language,
            "quality_score": self.quality_score,
            "has_image": len(self.images) > 0
        }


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

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "news_id": self.news_id,
            "title_summary": self.title_summary,
            "brief_summary": self.brief_summary,
            "detail_summary": self.detail_summary,
            "qa_pairs": self.qa_pairs,
            "source_citation": self.source_citation,
            "generated_at": self.generated_at.isoformat()
        }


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
        """转换为数据库存储格式"""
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

    @classmethod
    def from_db_dict(cls, data: Dict[str, Any]) -> "UserPreferences":
        """从数据库字典创建对象"""
        def safe_json_loads(val, default):
            if val is None:
                return default
            try:
                return json.loads(val) if isinstance(val, str) else default
            except:
                return default

        return cls(
            user_id=data["user_id"],
            interests=safe_json_loads(data.get("interests"), ["AI", "体育", "科技"]),
            blocked_sources=safe_json_loads(data.get("blocked_sources"), []),
            push_times=safe_json_loads(data.get("push_times"), ["08:00", "12:00", "18:00"]),
            quiet_hours=safe_json_loads(data.get("quiet_hours"), {"start": "22:00", "end": "08:00"}),
            language_preference=data.get("language_preference", "zh"),
            max_daily_push=data.get("max_daily_push", 3),
            push_enabled=bool(data.get("push_enabled", True))
        )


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

    def to_db_dict(self) -> Dict[str, Any]:
        """转换为数据库存储格式"""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "news_id": self.news_id,
            "push_time": self.push_time.isoformat(),
            "status": self.status,
            "read_at": self.read_at.isoformat() if self.read_at else None,
            "feedback": self.feedback
        }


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
        """转换为数据库存储格式"""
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

    @classmethod
    def from_db_dict(cls, data: Dict[str, Any]) -> "NewsSource":
        """从数据库字典创建对象"""
        return cls(
            id=data["id"],
            name=data["name"],
            type=data["type"],
            config=json.loads(data["config"]) if data.get("config") else {},
            category=data.get("category", ""),
            enabled=bool(data.get("enabled", True)),
            last_fetch=datetime.fromisoformat(data["last_fetch"]) if data.get("last_fetch") else None,
            fetch_count=data.get("fetch_count", 0),
            error_count=data.get("error_count", 0)
        )


@dataclass
class RawNewsItem:
    """采集的原始新闻条目（未解析）"""
    title: str = ""
    url: str = ""
    summary: str = ""
    published: Optional[datetime] = None
    source: str = ""
    category: str = ""
    author: str = ""
    html: str = ""

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "title": self.title,
            "url": self.url,
            "summary": self.summary,
            "published": self.published.isoformat() if self.published else None,
            "source": self.source,
            "category": self.category,
            "author": self.author,
            "html": self.html
        }
