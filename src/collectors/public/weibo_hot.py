"""微博财经热搜采集器"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

import httpx

from src.collectors.base import BaseCollector
from src.domain.signal import Signal


class WeiboHotCollector(BaseCollector):
    """
    微博热搜采集器（财经过滤）。

    数据特点：散户情绪风向标，需财经关键词过滤。
    """

    name = "微博热搜"
    source_type = "hot_search"
    source_layer = "public"
    credibility = 0.5
    market = ["cn"]
    schedule = "30min"

    # 微博热搜接口需要登录态，暂时标记为不可用
    # TODO: 接入 hot-radar 或配置 Cookie 后启用
    def is_available(self) -> bool:
        return False

    API_URL = "https://m.weibo.cn/api/container/getIndex"
    FINANCE_KEYWORDS = {
        "股", "A股", "港股", "美股", "涨", "跌", "基金", "板块", "牛市", "熊市",
        "利好", "利空", "央行", "降息", "加息", "IPO", "财报", "茅台", "新能源",
        "芯片", "半导体", "AI", "人工智能", "房地产", "银行", "证券", "期货",
    }

    def collect(self) -> list[Signal]:
        try:
            resp = httpx.get(
                self.API_URL,
                params={"containerid": "106003type=25&t=3&disable_hot=1&filter_type=realtimehot"},
                headers={
                    "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X)",
                    "Referer": "https://m.weibo.cn/",
                },
                timeout=15,
            )
            resp.raise_for_status()
            data = resp.json()
        except Exception:
            return []

        signals = []
        now = datetime.now()
        for card in data.get("data", {}).get("cards", []):
            for item in card.get("card_group", []):
                sig = self._to_signal(item, now)
                if sig:
                    signals.append(sig)
        return signals

    def _to_signal(self, raw: dict, now: datetime) -> Optional[Signal]:
        desc = raw.get("desc", "")
        if not desc:
            return None

        # 财经过滤
        if not any(kw in desc for kw in self.FINANCE_KEYWORDS):
            return None

        heat = raw.get("desc_extr", 0) or 0
        if isinstance(heat, str):
            heat = int(heat) if heat.isdigit() else 0

        return Signal(
            id=f"wb_hot:{hash(desc) & 0xFFFFFFFF}:{now.strftime('%Y%m%d%H')}",
            source=self.name,
            source_type=self.source_type,
            source_layer=self.source_layer,
            credibility=self.credibility,
            market="cn",
            title=desc[:200],
            content=None,
            published_at=now,
            sentiment_score=None,
            sentiment_label=None,
            symbols=[],
            heat=heat,
            url=raw.get("scheme"),
        )
