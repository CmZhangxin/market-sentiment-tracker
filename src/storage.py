"""Persistent storage for historical sentiment data"""

from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any


class SentimentStore:
    """本地 JSON 文件存储历史情绪数据

    Production 环境应替换为 Redis / PostgreSQL / ClickHouse
    """

    def __init__(self, data_dir: str | None = None):
        self.data_dir = Path(data_dir or os.getenv(
            "SENTIMENT_DATA_DIR",
            os.path.expanduser("~/.market-sentiment-tracker/data")
        ))
        self.data_dir.mkdir(parents=True, exist_ok=True)

    def save_daily_score(self, symbol: str, date: datetime, score: int,
                         news_count: int = 0, social_count: int = 0):
        """保存每日情绪快照"""
        file_path = self.data_dir / f"{symbol}.json"
        data = self._load_file(file_path)

        date_key = date.strftime("%Y-%m-%d")
        data[date_key] = {
            "date": date_key,
            "score": score,
            "news_count": news_count,
            "social_count": social_count,
        }

        self._save_file(file_path, data)

    def get_daily_scores(self, symbol: str, start: datetime, end: datetime) -> list[dict]:
        """获取历史每日情绪数据"""
        file_path = self.data_dir / f"{symbol}.json"
        data = self._load_file(file_path)

        start_key = start.strftime("%Y-%m-%d")
        end_key = end.strftime("%Y-%m-%d")

        results = []
        for date_key, entry in sorted(data.items()):
            if start_key <= date_key <= end_key:
                entry["date"] = datetime.strptime(date_key, "%Y-%m-%d")
                results.append(entry)

        return results

    def _load_file(self, path: Path) -> dict:
        if path.exists():
            try:
                return json.loads(path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, IOError):
                return {}
        return {}

    def _save_file(self, path: Path, data: dict):
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


# Global instance
sentiment_store = SentimentStore()
