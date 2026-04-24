#!/usr/bin/env python3
"""
数据库初始化脚本
创建SQLite数据库和所需表结构
"""

import sqlite3
import os
from pathlib import Path

# 数据库路径
DB_PATH = Path(__file__).parent.parent / "data" / "newsclaw.db"

# 数据库schema定义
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
CREATE INDEX IF NOT EXISTS idx_push_status ON push_records(status);
"""

# 初始化默认用户配置
DEFAULT_USER_SQL = """
INSERT OR IGNORE INTO user_preferences (user_id, interests, blocked_sources, push_times, quiet_hours, language_preference, max_daily_push, push_enabled)
VALUES (
    'default',
    '["AI", "体育", "科技"]',
    '[]',
    '["08:00", "12:00", "18:00"]',
    '{"start": "22:00", "end": "08:00"}',
    'zh',
    3,
    1
);
"""


def init_database():
    """初始化数据库"""
    # 确保data目录存在
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    # 如果数据库已存在，删除它以重新初始化
    if DB_PATH.exists():
        print(f"数据库已存在: {DB_PATH}")
        response = input("是否重新初始化数据库？这将清除所有现有数据。(y/N): ")
        if response.lower() != 'y':
            print("取消初始化")
            return False
        DB_PATH.unlink()
        print("已删除旧数据库")

    # 创建数据库连接
    conn = sqlite3.connect(str(DB_PATH))
    cursor = conn.cursor()

    # 执行schema
    print("创建数据表...")
    cursor.executescript(SCHEMA)
    print("数据表创建完成")

    # 插入默认用户配置
    print("插入默认用户配置...")
    cursor.executescript(DEFAULT_USER_SQL)
    print("默认用户配置创建完成")

    # 提交并关闭
    conn.commit()
    conn.close()

    print(f"\n数据库初始化完成: {DB_PATH}")
    return True


def check_database():
    """检查数据库状态"""
    if not DB_PATH.exists():
        print("数据库不存在，请先运行 init_db.py")
        return False

    conn = sqlite3.connect(str(DB_PATH))
    cursor = conn.cursor()

    # 检查各表是否存在
    tables = ['news_articles', 'user_preferences', 'push_records', 'news_sources']
    print("\n数据库状态检查:")
    print("-" * 40)

    for table in tables:
        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table,)
        )
        exists = cursor.fetchone() is not None
        status = "✓" if exists else "✗"
        print(f"  {status} {table}")

    # 统计各表记录数
    print("\n记录统计:")
    print("-" * 40)

    for table in tables:
        cursor.execute(f"SELECT COUNT(*) FROM {table}")
        count = cursor.fetchone()[0]
        print(f"  {table}: {count} 条记录")

    conn.close()
    return True


def show_tables():
    """显示数据库表结构"""
    if not DB_PATH.exists():
        print("数据库不存在")
        return

    conn = sqlite3.connect(str(DB_PATH))
    cursor = conn.cursor()

    tables = ['news_articles', 'user_preferences', 'push_records', 'news_sources']

    for table in tables:
        print(f"\n{'=' * 50}")
        print(f"表: {table}")
        print('=' * 50)

        cursor.execute(f"PRAGMA table_info({table})")
        columns = cursor.fetchall()

        for col in columns:
            print(f"  {col[1]:20} {col[2]:15} null={col[3]} default={col[4]}")

    conn.close()


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        if sys.argv[1] == "--check":
            check_database()
        elif sys.argv[1] == "--tables":
            show_tables()
        else:
            print(f"未知参数: {sys.argv[1]}")
            print("用法: python init_db.py [--check|--tables]")
    else:
        init_database()
        print("\n初始化完成后，可以使用 --check 参数检查数据库状态")
