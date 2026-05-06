import sqlite3
import json
from datetime import datetime

DATABASE_PATH = "data/app.db"


def get_connection():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS trends (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            rank INTEGER NOT NULL,
            title TEXT NOT NULL,
            hot_value INTEGER,
            fetch_time DATETIME NOT NULL
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS articles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            trend_ids TEXT,
            title TEXT,
            content_md TEXT,
            content_html TEXT,
            created_at DATETIME NOT NULL
        )
    """)
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_trends_fetch_time ON trends(fetch_time)
    """)
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_articles_created_at ON articles(created_at)
    """)
    conn.commit()
    conn.close()


def save_trends(trends: list[dict]):
    conn = get_connection()
    cursor = conn.cursor()
    now = datetime.now().isoformat()
    for t in trends:
        cursor.execute(
            "INSERT INTO trends (rank, title, hot_value, fetch_time) VALUES (?, ?, ?, ?)",
            (t["rank"], t["title"], t["hot_value"], now),
        )
    conn.commit()
    conn.close()


def save_article(trend_ids: list[int], title: str, content_md: str, content_html: str) -> int:
    conn = get_connection()
    cursor = conn.cursor()
    now = datetime.now().isoformat()
    cursor.execute(
        "INSERT INTO articles (trend_ids, title, content_md, content_html, created_at) VALUES (?, ?, ?, ?, ?)",
        (json.dumps(trend_ids), title, content_md, content_html, now),
    )
    conn.commit()
    article_id = cursor.lastrowid
    conn.close()
    return article_id


def get_latest_trends(limit: int = 5) -> list[dict]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM trends ORDER BY fetch_time DESC, rank ASC LIMIT ?",
        (limit * 100,),
    )
    rows = cursor.fetchall()
    conn.close()
    if not rows:
        return []
    latest_time = rows[0]["fetch_time"]
    result = [dict(r) for r in rows if r["fetch_time"] == latest_time]
    return result[:limit]


def get_articles(page: int = 1, per_page: int = 20) -> list[dict]:
    conn = get_connection()
    cursor = conn.cursor()
    offset = (page - 1) * per_page
    cursor.execute(
        "SELECT * FROM articles ORDER BY created_at DESC LIMIT ? OFFSET ?",
        (per_page, offset),
    )
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_article_by_id(article_id: int) -> dict | None:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM articles WHERE id = ?", (article_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def get_article_count() -> int:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) as cnt FROM articles")
    count = cursor.fetchone()["cnt"]
    conn.close()
    return count
