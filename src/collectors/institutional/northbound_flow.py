"""北向资金（陆股通）采集器 — 十大活跃股净买入"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

import httpx

from src.collectors.base import BaseCollector
from src.domain.signal import Signal


class NorthboundFlowCollector(BaseCollector):
    """
    北向资金（沪深股通）十大活跃股采集器。

    数据特点：
    - 外资 = A 股"最聪明的钱"，方向性信号极强
    - 每日收盘后更新，覆盖沪股通+深股通各 Top 10（约 20 只股票）
    - 净买入为正 = bullish 信号，净卖出为负 = bearish 信号
    - 与散户层方向不一致时 = 系统最核心的 cross_layer_divergence 信号

    来源：东方财富数据中心 — 沪深港通十大成交股
    """

    name = "北向资金"
    source_type = "rank"
    source_layer = "institutional"
    credibility = 0.95
    market = ["cn"]
    schedule = "daily"

    # 沪股通十大成交股
    HGT_URL = "https://datacenter-web.eastmoney.com/api/data/v1/get"
    # 深股通十大成交股
    SGT_URL = "https://datacenter-web.eastmoney.com/api/data/v1/get"

    def collect(self) -> list[Signal]:
        signals = []
        today = datetime.now().strftime("%Y-%m-%d")

        # 沪股通 Top 10
        signals.extend(self._fetch_top10(channel="hgt", trade_date=today))
        # 深股通 Top 10
        signals.extend(self._fetch_top10(channel="sgt", trade_date=today))

        return signals

    def _fetch_top10(self, channel: str, trade_date: str) -> list[Signal]:
        """获取某通道十大活跃股"""
        # 东方财富数据中心 API
        report_name = (
            "RPT_MUTUAL_STOCK_NORTHSTA"
            if channel == "hgt"
            else "RPT_MUTUAL_STOCK_NORTHSIT"
        )
        channel_label = "沪股通" if channel == "hgt" else "深股通"

        try:
            resp = httpx.get(
                self.HGT_URL,
                params={
                    "reportName": report_name,
                    "columns": "ALL",
                    "filter": f'(TRADE_DATE=\'{trade_date}\')',
                    "pageNumber": 1,
                    "pageSize": 10,
                    "sortTypes": -1,
                    "sortColumns": "NET_BUY_AMT",
                    "source": "WEB",
                    "client": "WEB",
                },
                headers={
                    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)",
                    "Referer": "https://data.eastmoney.com/",
                },
                timeout=15,
            )
            resp.raise_for_status()
            data = resp.json()
        except Exception:
            return []

        result = data.get("result", {})
        if not result:
            return []

        items = result.get("data", []) or []
        signals = []
        now = datetime.now()

        for i, item in enumerate(items):
            sig = self._to_signal(item, rank=i + 1, channel_label=channel_label, now=now)
            if sig:
                signals.append(sig)

        return signals

    def _to_signal(self, raw: dict, rank: int, channel_label: str, now: datetime) -> Optional[Signal]:
        code = raw.get("SECURITY_CODE", "") or raw.get("SECUCODE", "")
        name = raw.get("SECURITY_NAME", "") or raw.get("SECURITY_NAME_ABBR", "")
        if not code:
            return None

        # 清洗代码（去除 .SH/.SZ 后缀）
        symbol = code.split(".")[0] if "." in code else code

        # 核心指标：净买入金额（万元）
        net_buy_amt = raw.get("NET_BUY_AMT", 0) or 0  # 正=净买入，负=净卖出
        buy_amt = raw.get("BUY_AMT", 0) or 0
        sell_amt = raw.get("SELL_AMT", 0) or 0
        total_amt = raw.get("DEAL_AMT", 0) or raw.get("TOTAL_DEAL_AMT", 0) or 0

        # 方向判断：净买入为正=看涨信号
        direction_label = "净买入" if net_buy_amt > 0 else "净卖出"
        net_buy_display = abs(net_buy_amt) / 10000  # 转为亿元显示

        # 构建内容
        content_parts = [
            f"[{channel_label}] {direction_label} {net_buy_display:.2f}亿",
            f"买入 {buy_amt / 10000:.2f}亿",
            f"卖出 {sell_amt / 10000:.2f}亿",
        ]
        if total_amt:
            content_parts.append(f"成交 {total_amt / 10000:.2f}亿")
        content = " | ".join(content_parts)

        return Signal(
            id=f"north:{channel_label}:{symbol}:{now.strftime('%Y%m%d')}",
            source=self.name,
            source_type=self.source_type,
            source_layer=self.source_layer,
            credibility=self.credibility,
            market="cn",
            title=f"北向{direction_label}#{rank}: {name}({symbol}) {net_buy_display:.2f}亿",
            content=content,
            published_at=now,
            sentiment_score=None,
            sentiment_label=None,
            symbols=[symbol],
            heat=abs(int(net_buy_amt)),  # 用净买入绝对值作为热度
            url=f"https://data.eastmoney.com/hsgtcg/stock.html?scode={symbol}",
        )
