"""东方财富快讯采集器"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

import httpx

from src.collectors.base import BaseCollector
from src.domain.signal import Signal


class EastmoneyNewsCollector(BaseCollector):
    """东方财富 7×24 快讯"""

    name = "东方财富快讯"
    source_type = "news"
    source_layer = "media"
    credibility = 0.9
    market = ["cn", "hk"]
    schedule = "5min"

    API_URL = "https://np-listapi.eastmoney.com/comm/web/getFastNewsList"

    def collect(self) -> list[Signal]:
        import uuid
        try:
            resp = httpx.get(
                self.API_URL,
                params={
                    "client": "web",
                    "biz": "web_724",
                    "fastColumn": "",
                    "sortEnd": "",
                    "pageSize": 50,
                    "type": 1,
                    "req_trace": str(uuid.uuid4()),
                },
                timeout=15,
            )
            resp.raise_for_status()
            data = resp.json()
        except Exception:
            return []

        items = (data.get("data") or {}).get("fastNewsList", [])
        signals = []
        for item in items:
            sig = self._to_signal(item)
            if sig:
                signals.append(sig)
        return signals

    def _to_signal(self, raw: dict) -> Optional[Signal]:
        title = raw.get("title", "")
        if not title:
            return None

        digest = raw.get("digest", "")
        ts = raw.get("showTime", "")
        try:
            published_at = datetime.strptime(ts, "%Y-%m-%d %H:%M:%S") if ts else datetime.now()
        except ValueError:
            published_at = datetime.now()

        return Signal(
            id=f"em_news:{raw.get('code', '')}",
            source=self.name,
            source_type=self.source_type,
            source_layer=self.source_layer,
            credibility=self.credibility,
            market="cn",
            title=title[:200],
            content=digest or None,
            published_at=published_at,
            sentiment_score=None,
            sentiment_label=None,
            symbols=[],
            heat=0,
            url=raw.get("url"),
        )
