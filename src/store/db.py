"""数据库连接与表初始化"""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path

DB_PATH = os.getenv(
    "SENTIMENT_DB_PATH",
    os.path.expanduser("~/.market-sentiment-tracker/sentiment.db"),
)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS signals (
    id TEXT PRIMARY KEY,
    source TEXT NOT NULL,
    source_type TEXT NOT NULL,
    source_layer TEXT NOT NULL DEFAULT 'professional',
    credibility REAL NOT NULL DEFAULT 1.0,
    market TEXT NOT NULL DEFAULT 'cn',
    title TEXT NOT NULL,
    content TEXT,
    published_at TEXT NOT NULL,
    sentiment_score REAL,
    sentiment_label TEXT,
    symbols TEXT NOT NULL DEFAULT '[]',
    heat INTEGER NOT NULL DEFAULT 0,
    url TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_signals_published_at ON signals(published_at);
CREATE INDEX IF NOT EXISTS idx_signals_source ON signals(source);
CREATE INDEX IF NOT EXISTS idx_signals_source_layer ON signals(source_layer);

CREATE TABLE IF NOT EXISTS events (
    id TEXT PRIMARY KEY,
    topic TEXT NOT NULL,
    keywords TEXT NOT NULL DEFAULT '[]',
    stage TEXT NOT NULL DEFAULT 'emerging',
    direction TEXT NOT NULL DEFAULT 'heating',
    first_seen TEXT NOT NULL,
    peak_time TEXT,
    last_signal_at TEXT NOT NULL,
    signal_count INTEGER NOT NULL DEFAULT 0,
    platforms TEXT NOT NULL DEFAULT '[]',
    propagation TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS consensus_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id TEXT NOT NULL,
    computed_at TEXT NOT NULL DEFAULT (datetime('now')),
    pro_direction REAL DEFAULT 0,
    pro_strength REAL DEFAULT 0,
    pro_coherence REAL DEFAULT 0,
    pub_direction REAL DEFAULT 0,
    pub_strength REAL DEFAULT 0,
    pub_coherence REAL DEFAULT 0,
    overall_direction REAL DEFAULT 0,
    overall_strength REAL DEFAULT 0,
    overall_coherence REAL DEFAULT 0,
    stage TEXT DEFAULT 'forming',
    FOREIGN KEY (event_id) REFERENCES events(id)
);

CREATE INDEX IF NOT EXISTS idx_consensus_event ON consensus_history(event_id, computed_at);

CREATE TABLE IF NOT EXISTS alerts (
    id TEXT PRIMARY KEY,
    event_id TEXT NOT NULL,
    alert_type TEXT NOT NULL,
    severity TEXT NOT NULL DEFAULT 'medium',
    message TEXT,
    triggered_at TEXT NOT NULL,
    data TEXT NOT NULL DEFAULT '{}',
    FOREIGN KEY (event_id) REFERENCES events(id)
);

CREATE TABLE IF NOT EXISTS watchlist (
    symbol TEXT PRIMARY KEY,
    name TEXT,
    added_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


def get_db(db_path: str | None = None) -> sqlite3.Connection:
    """获取数据库连接（自动建库建表）"""
    path = db_path or DB_PATH
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.executescript(_SCHEMA)
    return conn
