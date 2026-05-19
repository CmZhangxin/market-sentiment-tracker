"""同花顺热股榜采集器"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

import httpx

from src.collectors.base import BaseCollector
from src.domain.signal import Signal


class TonghuashunHotCollector(BaseCollector):
    """
    同花顺热股榜采集器。

    数据特点：100只热门股实时排名，含热度值、涨跌、概念标签、连板标记。
    信号质量极高——直接反映活跃交易者的关注焦点。
    """

    name = "同花顺热股"
    source_type = "rank"
    source_layer = "trader"
    credibility = 0.85
    market = ["cn"]
    schedule = "30min"

    API_URL = "https://dq.10jqka.com.cn/fuyao/hot_list_data/out/hot_list/v1/stock"

    def collect(self) -> list[Signal]:
        try:
            resp = httpx.get(
                self.API_URL,
                params={"stock_type": "a", "type": "hour", "list_type": "normal"},
                headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"},
                timeout=15,
            )
            resp.raise_for_status()
            data = resp.json()
        except Exception:
            return []

        items = (data.get("data") or {}).get("stock_list", [])
        signals = []
        now = datetime.now()
        for item in items:
            sig = self._to_signal(item, now)
            if sig:
                signals.append(sig)
        return signals

    def _to_signal(self, raw: dict, now: datetime) -> Optional[Signal]:
        code = raw.get("code", "")
        name = raw.get("name", "")
        if not code or not name:
            return None

        order = raw.get("order", 0)
        rate = float(raw.get("rate", 0))  # 热度值
        rise_and_fall = raw.get("rise_and_fall", 0)

        # 提取概念标签和人气标签
        tags = raw.get("tag", {})
        concept_tags = tags.get("concept_tag", [])
        popularity_tag = tags.get("popularity_tag", "")

        # 构建内容（概念+标签信息）
        content_parts = []
        if concept_tags:
            content_parts.append(f"概念: {', '.join(concept_tags[:3])}")
        if popularity_tag:
            content_parts.append(f"标记: {popularity_tag}")
        content = "; ".join(content_parts) if content_parts else None

        return Signal(
            id=f"ths_hot:{code}:{now.strftime('%Y%m%d%H')}",
            source=self.name,
            source_type=self.source_type,
            source_layer=self.source_layer,
            credibility=self.credibility,
            market="cn",
            title=f"热股#{order}: {name}({code})",
            content=content,
            published_at=now,
            sentiment_score=None,
            sentiment_label=None,
            symbols=[code],
            heat=int(rate),
            url=f"https://www.iwencai.com/unifiedwap/result?w={code}",
        )
