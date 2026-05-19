"""新浪财经7x24实时快讯采集器"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Optional

import httpx

from src.collectors.base import BaseCollector
from src.domain.signal import Signal


class Sina724Collector(BaseCollector):
    """
    新浪财经7x24小时直播采集器。

    数据特点：全球财经实时快讯，与财联社互补，覆盖海外市场消息。
    """

    name = "新浪7x24"
    source_type = "news"
    source_layer = "media"
    credibility = 0.9
    market = ["cn", "hk", "us"]
    schedule = "5min"

    API_URL = "https://zhibo.sina.com.cn/api/zhibo/feed"

    def collect(self) -> list[Signal]:
        try:
            resp = httpx.get(
                self.API_URL,
                params={"page": 1, "page_size": 30, "zhibo_id": 152, "tag_id": 0, "type": 0},
                headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"},
                timeout=15,
            )
            resp.raise_for_status()
            data = resp.json()
        except Exception:
            return []

        items = (data.get("result") or {}).get("data", {}).get("feed", {}).get("list", [])
        signals = []
        for item in items:
            sig = self._to_signal(item)
            if sig:
                signals.append(sig)
        return signals

    def _to_signal(self, raw: dict) -> Optional[Signal]:
        rich_text = raw.get("rich_text", "")
        if not rich_text:
            return None

        # 清理 HTML 标签
        text = re.sub(r'<[^>]+>', '', rich_text).strip()
        if not text:
            return None

        # 提取标题（取方括号内的文字，或前60字）
        title_match = re.match(r'[【\[](.+?)[】\]]', text)
        if title_match:
            title = title_match.group(1)
        else:
            title = text[:60]

        # 时间
        create_time = raw.get("create_time", "")
        try:
            published_at = datetime.strptime(create_time, "%Y-%m-%d %H:%M:%S") if create_time else datetime.now()
        except ValueError:
            published_at = datetime.now()

        return Signal(
            id=f"sina724:{raw.get('id', '')}",
            source=self.name,
            source_type=self.source_type,
            source_layer=self.source_layer,
            credibility=self.credibility,
            market="cn",
            title=title[:200],
            content=text[:500] if len(text) > 60 else None,
            published_at=published_at,
            sentiment_score=None,
            sentiment_label=None,
            symbols=[],
            heat=0,
            url=None,
        )
