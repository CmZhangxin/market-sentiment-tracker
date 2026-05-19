"""signals 表 CRUD 操作"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timedelta
from typing import Optional

from src.domain.signal import Signal


class SignalStore:
    """Signal 持久化操作"""

    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def save(self, signal: Signal) -> bool:
        """保存单条 Signal，已存在则跳过。返回是否新增。"""
        try:
            self.conn.execute(
                """INSERT OR IGNORE INTO signals 
                   (id, source, source_type, source_layer, credibility, market,
                    title, content, published_at, sentiment_score, sentiment_label,
                    symbols, heat, url)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    signal.id,
                    signal.source,
                    signal.source_type,
                    signal.source_layer,
                    signal.credibility,
                    signal.market,
                    signal.title,
                    signal.content,
                    signal.published_at.isoformat(),
                    signal.sentiment_score,
                    signal.sentiment_label,
                    json.dumps(signal.symbols, ensure_ascii=False),
                    signal.heat,
                    signal.url,
                ),
            )
            self.conn.commit()
            return self.conn.total_changes > 0
        except sqlite3.IntegrityError:
            return False

    def save_batch(self, signals: list[Signal]) -> int:
        """批量保存，返回新增数量（自动去重）"""
        count = 0
        for sig in signals:
            before = self.conn.total_changes
            self.conn.execute(
                """INSERT OR IGNORE INTO signals 
                   (id, source, source_type, source_layer, credibility, market,
                    title, content, published_at, sentiment_score, sentiment_label,
                    symbols, heat, url)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    sig.id,
                    sig.source,
                    sig.source_type,
                    sig.source_layer,
                    sig.credibility,
                    sig.market,
                    sig.title,
                    sig.content,
                    sig.published_at.isoformat(),
                    sig.sentiment_score,
                    sig.sentiment_label,
                    json.dumps(sig.symbols, ensure_ascii=False),
                    sig.heat,
                    sig.url,
                ),
            )
            if self.conn.total_changes > before:
                count += 1
        self.conn.commit()
        return count

    def get_by_id(self, signal_id: str) -> Optional[Signal]:
        """按 ID 查询"""
        row = self.conn.execute(
            "SELECT * FROM signals WHERE id = ?", (signal_id,)
        ).fetchone()
        if row is None:
            return None
        return self._row_to_signal(row)

    def get_recent(self, limit: int = 50, hours: int = 24) -> list[Signal]:
        """获取最近 N 条信号"""
        rows = self.conn.execute(
            """SELECT * FROM signals 
               ORDER BY published_at DESC LIMIT ?""",
            (limit,),
        ).fetchall()
        return [self._row_to_signal(r) for r in rows]

    def get_by_source_layer(
        self, layer: str, hours: int = 24
    ) -> list[Signal]:
        """按来源层级查询最近信号"""
        since = (datetime.now() - timedelta(hours=hours)).isoformat()
        rows = self.conn.execute(
            """SELECT * FROM signals 
               WHERE source_layer = ? AND published_at >= ?
               ORDER BY published_at DESC""",
            (layer, since),
        ).fetchall()
        return [self._row_to_signal(r) for r in rows]

    def get_count_since(self, hours: int = 24) -> int:
        """统计最近时间窗口内信号数"""
        since = (datetime.now() - timedelta(hours=hours)).isoformat()
        row = self.conn.execute(
            "SELECT COUNT(*) FROM signals WHERE published_at >= ?", (since,)
        ).fetchone()
        return row[0]

    def _row_to_signal(self, row: sqlite3.Row) -> Signal:
        """数据库行 → Signal 对象"""
        return Signal(
            id=row["id"],
            source=row["source"],
            source_type=row["source_type"],
            source_layer=row["source_layer"],
            credibility=row["credibility"],
            market=row["market"],
            title=row["title"],
            content=row["content"],
            published_at=datetime.fromisoformat(row["published_at"]),
            sentiment_score=row["sentiment_score"],
            sentiment_label=row["sentiment_label"],
            symbols=json.loads(row["symbols"]) if row["symbols"] else [],
            heat=row["heat"],
            url=row["url"],
        )
