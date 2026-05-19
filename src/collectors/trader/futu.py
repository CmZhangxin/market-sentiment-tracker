"""富途牛牛社区采集器"""

from __future__ import annotations

import os
from datetime import datetime
from typing import Optional

import httpx

from src.collectors.base import BaseCollector
from src.domain.signal import Signal


class FutuCollector(BaseCollector):
    """
    富途牛牛/moomoo 社区采集器。

    覆盖: 港股/美股讨论
    需要: SENTIMENT_FUTU_TOKEN 环境变量
    """

    name = "富途牛牛"
    source_type = "rank"
    source_layer = "trader"
    credibility = 0.7
    market = ["hk", "us"]
    schedule = "30min"

    API_URL = "https://www.futunn.com/quote-api/hot-stock"

    def __init__(self):
        self.token = os.getenv("SENTIMENT_FUTU_TOKEN", "")

    def is_available(self) -> bool:
        return bool(self.token)

    def collect(self) -> list[Signal]:
        if not self.is_available():
            return []

        signals = []
        for market_code in ["HK", "US"]:
            signals.extend(self._fetch_market(market_code))
        return signals

    def _fetch_market(self, market_code: str) -> list[Signal]:
        try:
            resp = httpx.get(
                self.API_URL,
                params={"market": market_code, "limit": 30},
                headers={
                    "User-Agent": "Mozilla/5.0",
                    "Futu-Token": self.token,
                },
                timeout=15,
            )
            resp.raise_for_status()
            data = resp.json()
        except Exception:
            return []

        items = (data.get("data") or {}).get("list", [])
        signals = []
        now = datetime.now()
        market = "hk" if market_code == "HK" else "us"

        for i, item in enumerate(items):
            sig = self._to_signal(item, rank=i + 1, now=now, market=market)
            if sig:
                signals.append(sig)
        return signals

    def _to_signal(self, raw: dict, rank: int, now: datetime, market: str) -> Optional[Signal]:
        code = raw.get("code", "")
        name = raw.get("name", "")
        if not code:
            return None

        return Signal(
            id=f"futu:{code}:{now.strftime('%Y%m%d%H')}",
            source=self.name,
            source_type=self.source_type,
            source_layer=self.source_layer,
            credibility=self.credibility,
            market=market,
            title=f"富途热议#{rank}: {name}({code})",
            content=None,
            published_at=now,
            sentiment_score=None,
            sentiment_label=None,
            symbols=[code],
            heat=raw.get("discussion_count", 0),
            url=None,
        )
