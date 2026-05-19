"""华尔街见闻快讯采集器"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

import httpx

from src.collectors.base import BaseCollector
from src.domain.signal import Signal


class WallstreetcnCollector(BaseCollector):
    """
    华尔街见闻快讯采集器。

    数据特点：高质量财经快讯，含机构观点类信息，覆盖全球市场。
    """

    name = "华尔街见闻"
    source_type = "news"
    source_layer = "media"
    credibility = 0.9
    market = ["cn", "hk", "us"]
    schedule = "5min"

    API_URL = "https://api-one.wallstcn.com/apiv1/content/lives"

    def collect(self) -> list[Signal]:
        try:
            resp = httpx.get(
                self.API_URL,
                params={"channel": "global-channel", "limit": 30},
                headers={"User-Agent": "Mozilla/5.0"},
                timeout=15,
            )
            resp.raise_for_status()
            data = resp.json()
        except Exception:
            return []

        items = (data.get("data") or {}).get("items", [])
        signals = []
        for item in items:
            sig = self._to_signal(item)
            if sig:
                signals.append(sig)
        return signals

    def _to_signal(self, raw: dict) -> Optional[Signal]:
        title = raw.get("title", "") or ""
        content_text = raw.get("content_text", "") or ""

        # 优先用 title，没有则取 content_text 前60字
        if title:
            display_title = title
        elif content_text:
            display_title = content_text[:60]
        else:
            return None

        # 时间
        display_time = raw.get("display_time", 0)
        published_at = datetime.fromtimestamp(display_time) if display_time else datetime.now()

        # 互动量
        comment_count = raw.get("comment_count", 0) or 0

        return Signal(
            id=f"wallst:{raw.get('id', '')}",
            source=self.name,
            source_type=self.source_type,
            source_layer=self.source_layer,
            credibility=self.credibility,
            market="cn",
            title=display_title[:200],
            content=content_text[:500] if content_text and len(content_text) > 60 else None,
            published_at=published_at,
            sentiment_score=None,
            sentiment_label=None,
            symbols=[],
            heat=comment_count,
            url=None,
        )
