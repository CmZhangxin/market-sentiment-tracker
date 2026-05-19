"""财联社电报采集器"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

import httpx

from src.collectors.base import BaseCollector
from src.domain.signal import Signal


class ClsCollector(BaseCollector):
    """
    财联社电报采集器。

    数据特点：高频快讯，无需认证，专业财经信息源。
    """

    name = "财联社"
    source_type = "news"
    source_layer = "media"
    credibility = 1.0
    market = ["cn"]
    schedule = "5min"

    API_URL = "https://www.cls.cn/nodeapi/telegraphList"

    def collect(self) -> list[Signal]:
        """拉取最新电报"""
        import time
        try:
            resp = httpx.get(
                self.API_URL,
                params={"app": "CailianpressWeb", "os": "web", "sv": "8.4.6", "page": 1, "rn": 30, "_": int(time.time())},
                headers={"Referer": "https://www.cls.cn/telegraph", "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"},
                timeout=15,
            )
            resp.raise_for_status()
            data = resp.json()
        except Exception:
            return []

        items = data.get("data", [])
        if isinstance(items, dict):
            items = items.get("roll_data", [])
        signals = []
        for item in items:
            sig = self._to_signal(item)
            if sig:
                signals.append(sig)
        return signals

    def _to_signal(self, raw: dict) -> Optional[Signal]:
        """原始数据 → Signal"""
        title = raw.get("title") or raw.get("content", "")
        if not title:
            return None

        # 提取股票代码（字段名为 stock_list）
        symbols = []
        for stock in raw.get("stock_list", []):
            code = stock.get("StockID", "")
            if code:
                symbols.append(code)

        # 时间戳转换
        ts = raw.get("ctime", 0)
        published_at = datetime.fromtimestamp(ts) if ts else datetime.now()

        return Signal(
            id=f"cls:{raw.get('id', '')}",
            source=self.name,
            source_type=self.source_type,
            source_layer=self.source_layer,
            credibility=self.credibility,
            market="cn",
            title=title[:200],
            content=raw.get("content"),
            published_at=published_at,
            sentiment_score=None,
            sentiment_label=None,
            symbols=symbols,
            heat=raw.get("reading_num", 0),
            url=f"https://www.cls.cn/detail/{raw.get('id', '')}",
        )
