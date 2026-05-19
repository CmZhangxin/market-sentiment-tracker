"""雪球社区采集器"""

from __future__ import annotations

import os
from datetime import datetime
from typing import Optional

import httpx

from src.collectors.base import BaseCollector
from src.domain.signal import Signal


class XueqiuCollector(BaseCollector):
    """
    雪球社区采集器。

    覆盖: A股/港股/美股热门讨论
    需要: SENTIMENT_XUEQIU_COOKIE 环境变量
    """

    name = "雪球"
    source_type = "news"
    source_layer = "trader"
    credibility = 0.7
    market = ["cn", "hk", "us"]
    schedule = "30min"

    API_URL = "https://xueqiu.com/statuses/hot/listV2.json"

    def __init__(self):
        self.cookie = os.getenv("SENTIMENT_XUEQIU_COOKIE", "")

    def is_available(self) -> bool:
        return bool(self.cookie)

    def collect(self) -> list[Signal]:
        try:
            client = httpx.Client(
                headers={
                    "User-Agent": "Mozilla/5.0",
                    "Cookie": self.cookie,
                    "Origin": "https://xueqiu.com",
                },
                timeout=15,
            )
            resp = client.get(
                self.API_URL,
                params={"since_id": -1, "max_id": -1, "size": 30},
            )
            resp.raise_for_status()
            data = resp.json()
        except Exception:
            return []

        signals = []
        for item in data.get("items", []):
            sig = self._to_signal(item)
            if sig:
                signals.append(sig)
        return signals

    def _to_signal(self, raw: dict) -> Optional[Signal]:
        original = raw.get("original_status", raw)
        title = original.get("title") or original.get("description", "")[:80]
        if not title:
            return None

        ts = original.get("created_at", 0)
        published_at = datetime.fromtimestamp(ts / 1000) if ts else datetime.now()

        return Signal(
            id=f"xq:{original.get('id', '')}",
            source=self.name,
            source_type=self.source_type,
            source_layer=self.source_layer,
            credibility=self.credibility,
            market="cn",
            title=title[:200],
            content=original.get("description", "")[:500] or None,
            published_at=published_at,
            sentiment_score=None,
            sentiment_label=None,
            symbols=[],
            heat=original.get("reply_count", 0) + original.get("retweet_count", 0),
            url=f"https://xueqiu.com{original.get('target', '')}",
        )
