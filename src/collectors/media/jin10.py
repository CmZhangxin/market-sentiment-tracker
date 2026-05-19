"""金十数据快讯采集器"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Optional

import httpx

from src.collectors.base import BaseCollector
from src.domain.signal import Signal


class Jin10Collector(BaseCollector):
    """
    金十数据快讯采集器。

    数据特点：全球宏观财经快讯，有重要性标记(important)，覆盖海外市场。
    """

    name = "金十数据"
    source_type = "news"
    source_layer = "media"
    credibility = 0.85
    market = ["cn", "hk", "us"]
    schedule = "5min"

    API_URL = "https://flash-api.jin10.com/get_flash_list"

    def collect(self) -> list[Signal]:
        try:
            resp = httpx.get(
                self.API_URL,
                params={"channel": "-8200", "max_time": "", "vip": 1},
                headers={
                    "User-Agent": "Mozilla/5.0",
                    "x-app-id": "bVBF4FyRTn5NJF5n",
                    "x-version": "1.0.0",
                },
                timeout=15,
            )
            resp.raise_for_status()
            data = resp.json()
        except Exception:
            return []

        items = data.get("data", [])
        signals = []
        for item in items:
            sig = self._to_signal(item)
            if sig:
                signals.append(sig)
        return signals

    def _to_signal(self, raw: dict) -> Optional[Signal]:
        d = raw.get("data", {})
        content = d.get("content", "") or d.get("title", "")
        if not content:
            return None

        # 清理 HTML 标签
        text = re.sub(r"<[^>]+>", "", content).strip()
        if not text or len(text) < 5:
            return None

        # 提取标题（方括号内容或前60字）
        title_match = re.match(r"[【\[](.+?)[】\]]", text)
        title = title_match.group(1) if title_match else text[:60]

        # 时间
        time_str = raw.get("time", "")
        try:
            published_at = datetime.strptime(time_str, "%Y-%m-%d %H:%M:%S") if time_str else datetime.now()
        except ValueError:
            published_at = datetime.now()

        # 重要性作为热度
        important = raw.get("important", 0)
        heat = 100 if important else 0

        return Signal(
            id=f"jin10:{raw.get('id', '')}",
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
            heat=heat,
            url=None,
        )
