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
        """获取数据库连接"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def insert_news(self, news_dict: Dict[str, Any]) -> bool:
        """插入新闻记录"""
        try:
            conn = self._get_conn()
            cursor = conn.cursor()

            # 构建INSERT语句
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

    def get_news_by_id(self, news_id: str) -> Optional[Dict]:
        """根据ID获取新闻"""
        conn = self._get_conn()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM news_articles WHERE id = ?", (news_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return dict(row)
        return None

    def get_news_by_status(self, status: str, limit: int = 100) -> List[Dict]:
        """根据状态获取新闻"""
        conn = self._get_conn()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM news_articles WHERE status = ? ORDER BY published_at DESC LIMIT ?",
            (status, limit)
        )
        results = [dict(row) for row in cursor.fetchall()]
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
        results = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return results

    def get_high_quality_news(self, min_score: float = 0.6, limit: int = 20) -> List[Dict]:
        """获取高质量新闻"""
        conn = self._get_conn()
        cursor = conn.cursor()
        cursor.execute(
            """SELECT * FROM news_articles
               WHERE quality_score >= ? AND status = 'new'
               ORDER BY quality_score DESC, published_at DESC LIMIT ?""",
            (min_score, limit)
        )
        results = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return results

    def get_news_by_category(self, category: str, limit: int = 20) -> List[Dict]:
        """根据分类获取新闻"""
        conn = self._get_conn()
        cursor = conn.cursor()
        cursor.execute(
            """SELECT * FROM news_articles
               WHERE categories LIKE ? AND status = 'new'
               ORDER BY published_at DESC LIMIT ?""",
            (f"%{category}%", limit)
        )
        results = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return results

    def delete_old_news(self, days: int = 30) -> int:
        """删除旧新闻"""
        try:
            conn = self._get_conn()
            cursor = conn.cursor()
            cursor.execute(
                """DELETE FROM news_articles
                   WHERE created_at < datetime('now', ?)""",
                (f"-{days} days",)
            )
            deleted = cursor.rowcount
            conn.commit()
            conn.close()
            return deleted
        except Exception as e:
            print(f"Delete old news error: {e}")
            return 0


class UserPreferencesDB:
    """用户配置数据库操作"""

    def __init__(self, db_path: str = None):
        self.db_path = db_path or str(DB_PATH)

    def _get_conn(self) -> sqlite3.Connection:
        """获取数据库连接"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def get_preferences(self, user_id: str) -> Optional[Dict]:
        """获取用户配置"""
        conn = self._get_conn()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM user_preferences WHERE user_id = ?", (user_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return dict(row)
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

    def update_preference(self, user_id: str, key: str, value: Any) -> bool:
        """更新单个配置项"""
        try:
            conn = self._get_conn()
            cursor = conn.cursor()

            if isinstance(value, (list, dict)):
                value = json.dumps(value, ensure_ascii=False)

            cursor.execute(
                "UPDATE user_preferences SET ?, updated_at = ? WHERE user_id = ?".format(key),
                (value, datetime.now().isoformat(), user_id)
            )
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Update preference error: {e}")
            return False

    def list_all_users(self) -> List[str]:
        """列出所有用户ID"""
        conn = self._get_conn()
        cursor = conn.cursor()
        cursor.execute("SELECT user_id FROM user_preferences")
        results = [row[0] for row in cursor.fetchall()]
        conn.close()
        return results


class PushRecordDB:
    """推送记录数据库操作"""

    def __init__(self, db_path: str = None):
        self.db_path = db_path or str(DB_PATH)

    def _get_conn(self) -> sqlite3.Connection:
        """获取数据库连接"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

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

    def get_user_records(self, user_id: str, limit: int = 50) -> List[Dict]:
        """获取用户的推送记录"""
        conn = self._get_conn()
        cursor = conn.cursor()
        cursor.execute(
            """SELECT * FROM push_records
               WHERE user_id = ? ORDER BY push_time DESC LIMIT ?""",
            (user_id, limit)
        )
        results = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return results

    def get_pending_records(self, limit: int = 100) -> List[Dict]:
        """获取待推送记录"""
        conn = self._get_conn()
        cursor = conn.cursor()
        cursor.execute(
            """SELECT * FROM push_records
               WHERE status = 'pending' ORDER BY push_time ASC LIMIT ?""",
            (limit,)
        )
        results = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return results


class NewsSourceDB:
    """新闻源配置数据库操作"""

    def __init__(self, db_path: str = None):
        self.db_path = db_path or str(DB_PATH)

    def _get_conn(self) -> sqlite3.Connection:
        """获取数据库连接"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def insert_source(self, source_dict: Dict[str, Any]) -> bool:
        """插入新闻源"""
        try:
            conn = self._get_conn()
            cursor = conn.cursor()

            columns = ", ".join(source_dict.keys())
            placeholders = ", ".join(["?"] * len(source_dict))
            values = list(source_dict.values())

            cursor.execute(
                f"INSERT OR REPLACE INTO news_sources ({columns}) VALUES ({placeholders})",
                values
            )
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Insert source error: {e}")
            return False

    def get_enabled_sources(self) -> List[Dict]:
        """获取已启用的新闻源"""
        conn = self._get_conn()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM news_sources WHERE enabled = 1 ORDER BY name")
        results = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return results

    def update_fetch_time(self, source_id: str, success: bool = True) -> bool:
        """更新最后采集时间"""
        try:
            conn = self._get_conn()
            cursor = conn.cursor()

            if success:
                cursor.execute(
                    """UPDATE news_sources
                       SET last_fetch = ?, fetch_count = fetch_count + 1
                       WHERE id = ?""",
                    (datetime.now().isoformat(), source_id)
                )
            else:
                cursor.execute(
                    """UPDATE news_sources
                       SET error_count = error_count + 1
                       WHERE id = ?""",
                    (source_id,)
                )
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Update fetch time error: {e}")
            return False

    def get_sources_by_category(self, category: str) -> List[Dict]:
        """根据分类获取新闻源"""
        conn = self._get_conn()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM news_sources WHERE category = ? AND enabled = 1",
            (category,)
        )
        results = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return results
