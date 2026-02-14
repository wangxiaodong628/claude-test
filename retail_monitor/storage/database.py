"""SQLite 数据库模块 - 存储新闻文章和分析结果"""

import sqlite3
import logging
from datetime import datetime, timedelta
from contextlib import contextmanager
from typing import Optional

from retail_monitor.config import DB_PATH

logger = logging.getLogger(__name__)


class Database:
    def __init__(self, db_path=None):
        self.db_path = str(db_path or DB_PATH)
        self._ensure_dir()
        self._init_tables()

    def _ensure_dir(self):
        from pathlib import Path

        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def _connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_tables(self):
        with self._connect() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS articles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    url TEXT UNIQUE NOT NULL,
                    source TEXT,
                    content TEXT,
                    published_at TEXT,
                    keyword TEXT,
                    company TEXT,
                    fetched_at TEXT NOT NULL DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS analyses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    article_id INTEGER NOT NULL,
                    summary TEXT,
                    sentiment TEXT,
                    relevance_score REAL,
                    key_points TEXT,
                    analyzed_at TEXT NOT NULL DEFAULT (datetime('now')),
                    FOREIGN KEY (article_id) REFERENCES articles(id)
                );

                CREATE TABLE IF NOT EXISTS reports (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    report_date TEXT NOT NULL,
                    html_content TEXT,
                    article_count INTEGER,
                    sent_at TEXT,
                    created_at TEXT NOT NULL DEFAULT (datetime('now'))
                );

                CREATE INDEX IF NOT EXISTS idx_articles_url ON articles(url);
                CREATE INDEX IF NOT EXISTS idx_articles_fetched ON articles(fetched_at);
                CREATE INDEX IF NOT EXISTS idx_articles_keyword ON articles(keyword);
            """)
        logger.info("数据库初始化完成: %s", self.db_path)

    def insert_article(self, article: dict) -> Optional[int]:
        """插入文章，若 URL 已存在则跳过，返回文章 ID 或 None"""
        with self._connect() as conn:
            try:
                cursor = conn.execute(
                    """INSERT INTO articles
                       (title, url, source, content, published_at, keyword, company)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (
                        article["title"],
                        article["url"],
                        article.get("source", ""),
                        article.get("content", ""),
                        article.get("published_at", ""),
                        article.get("keyword", ""),
                        article.get("company", ""),
                    ),
                )
                return cursor.lastrowid
            except sqlite3.IntegrityError:
                logger.debug("文章已存在，跳过: %s", article["url"])
                return None

    def insert_analysis(self, article_id: int, analysis: dict):
        """插入分析结果"""
        import json

        with self._connect() as conn:
            conn.execute(
                """INSERT INTO analyses
                   (article_id, summary, sentiment, relevance_score, key_points)
                   VALUES (?, ?, ?, ?, ?)""",
                (
                    article_id,
                    analysis.get("summary", ""),
                    analysis.get("sentiment", ""),
                    analysis.get("relevance_score", 0.0),
                    json.dumps(
                        analysis.get("key_points", []), ensure_ascii=False
                    ),
                ),
            )

    def get_today_articles(self) -> list[dict]:
        """获取今日抓取的文章及其分析"""
        today = datetime.now().strftime("%Y-%m-%d")
        with self._connect() as conn:
            rows = conn.execute(
                """SELECT a.*, an.summary, an.sentiment,
                          an.relevance_score, an.key_points
                   FROM articles a
                   LEFT JOIN analyses an ON a.id = an.article_id
                   WHERE DATE(a.fetched_at) = ?
                   ORDER BY an.relevance_score DESC""",
                (today,),
            ).fetchall()
            return [dict(r) for r in rows]

    def get_articles_since(self, hours: int = 24) -> list[dict]:
        """获取最近 N 小时内的文章"""
        since = (datetime.now() - timedelta(hours=hours)).isoformat()
        with self._connect() as conn:
            rows = conn.execute(
                """SELECT a.*, an.summary, an.sentiment,
                          an.relevance_score, an.key_points
                   FROM articles a
                   LEFT JOIN analyses an ON a.id = an.article_id
                   WHERE a.fetched_at >= ?
                   ORDER BY an.relevance_score DESC""",
                (since,),
            ).fetchall()
            return [dict(r) for r in rows]

    def save_report(self, report_date: str, html_content: str, article_count: int):
        """保存报告记录"""
        with self._connect() as conn:
            conn.execute(
                """INSERT INTO reports (report_date, html_content, article_count)
                   VALUES (?, ?, ?)""",
                (report_date, html_content, article_count),
            )

    def mark_report_sent(self, report_date: str):
        """标记报告已发送"""
        with self._connect() as conn:
            conn.execute(
                """UPDATE reports SET sent_at = datetime('now')
                   WHERE report_date = ?""",
                (report_date,),
            )

    def get_stats(self) -> dict:
        """获取整体统计信息"""
        with self._connect() as conn:
            total = conn.execute("SELECT COUNT(*) FROM articles").fetchone()[0]
            today = conn.execute(
                "SELECT COUNT(*) FROM articles WHERE DATE(fetched_at) = DATE('now')"
            ).fetchone()[0]
            by_keyword = conn.execute(
                """SELECT keyword, COUNT(*) as cnt
                   FROM articles GROUP BY keyword ORDER BY cnt DESC"""
            ).fetchall()
            by_company = conn.execute(
                """SELECT company, COUNT(*) as cnt
                   FROM articles WHERE company != ''
                   GROUP BY company ORDER BY cnt DESC"""
            ).fetchall()
            return {
                "total_articles": total,
                "today_articles": today,
                "by_keyword": [dict(r) for r in by_keyword],
                "by_company": [dict(r) for r in by_company],
            }
