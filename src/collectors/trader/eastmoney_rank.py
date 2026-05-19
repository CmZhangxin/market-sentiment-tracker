"""东方财富人气榜采集器"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

import httpx

from src.collectors.base import BaseCollector
from src.domain.signal import Signal


class EastmoneyRankCollector(BaseCollector):
    """东方财富人气榜 — 反映活跃交易者关注度"""

    name = "东方财富人气榜"
    source_type = "rank"
    source_layer = "trader"
    credibility = 0.8
    market = ["cn"]
    schedule = "30min"

    API_URL = "https://emappdata.eastmoney.com/stockrank/getAllCurrentList"

    def collect(self) -> list[Signal]:
        try:
            resp = httpx.post(
                self.API_URL,
                json={
                    "appId": "appId01",
                    "globalId": "786e4c21-70dc-435a-93bb-38",
                    "marketType": "",
                    "pageNo": 1,
                    "pageSize": 50,
                },
                timeout=15,
            )
            resp.raise_for_status()
            data = resp.json()
        except Exception:
            return []

        items = data.get("data", [])
        signals = []
        now = datetime.now()
        for i, item in enumerate(items):
            sig = self._to_signal(item, rank=i + 1, now=now)
            if sig:
                signals.append(sig)
        return signals

    def _to_signal(self, raw: dict, rank: int, now: datetime) -> Optional[Signal]:
        code = raw.get("sc", "")
        name = raw.get("name", "")
        if not code:
            return None

        # 清洗代码（去市场前缀）
        symbol = code.split(".")[-1] if "." in code else code

        return Signal(
            id=f"em_rank:{symbol}:{now.strftime('%Y%m%d%H')}",
            source=self.name,
            source_type=self.source_type,
            source_layer=self.source_layer,
            credibility=self.credibility,
            market="cn",
            title=f"人气榜#{rank}: {name}({symbol})",
            content=None,
            published_at=now,
            sentiment_score=None,
            sentiment_label=None,
            symbols=[symbol],
            heat=raw.get("popularity", 0),
            url=None,
        )
