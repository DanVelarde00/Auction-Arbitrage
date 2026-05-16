import sqlite3
import os
from datetime import datetime
from config import DB_PATH


def get_conn():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS listings (
                id          TEXT PRIMARY KEY,
                site        TEXT NOT NULL,
                title       TEXT,
                url         TEXT,
                current_bid REAL,
                est_value   REAL,
                ratio       REAL,
                location    TEXT,
                ends_at     TEXT,
                alerted     INTEGER DEFAULT 0,
                seen_at     TEXT DEFAULT (datetime('now'))
            )
        """)
        conn.commit()


def is_seen(listing_id: str) -> bool:
    with get_conn() as conn:
        row = conn.execute("SELECT 1 FROM listings WHERE id = ?", (listing_id,)).fetchone()
        return row is not None


def save_listing(listing: dict):
    with get_conn() as conn:
        conn.execute("""
            INSERT OR IGNORE INTO listings
                (id, site, title, url, current_bid, est_value, ratio, location, ends_at, alerted)
            VALUES
                (:id, :site, :title, :url, :current_bid, :est_value, :ratio, :location, :ends_at, :alerted)
        """, listing)
        conn.commit()


def get_recent_alerts(hours: int = 24) -> list:
    with get_conn() as conn:
        rows = conn.execute("""
            SELECT * FROM listings
            WHERE alerted = 1
            AND seen_at >= datetime('now', ? || ' hours')
            ORDER BY ratio DESC
        """, (f"-{hours}",)).fetchall()
        return [dict(r) for r in rows]
