"""融资融券余额变动采集器 — 杠杆资金方向信号"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

import httpx

from src.collectors.base import BaseCollector
from src.domain.signal import Signal


class MarginTradingCollector(BaseCollector):
    """
    融资融券个股余额变动采集器。

    数据特点：
    - 融资买入 = 看涨（杠杆做多），融券卖出 = 看跌（杠杆做空）
    - 覆盖面极广：全市场约 2000+ 两融标的
    - 每日更新（T+1 收盘后）
    - credibility 略低于北向/龙虎榜（融资客含部分散户大户）
    - 系统作用：当北向和龙虎榜未覆盖时的 L1 兜底信号

    策略：只采集**余额变动排名前 50** 的个股（变动大=有信号价值）

    来源：东方财富数据中心 — 融资融券交易明细
    """

    name = "融资融券"
    source_type = "rank"
    source_layer = "institutional"
    credibility = 0.80
    market = ["cn"]
    schedule = "daily"

    API_URL = "https://datacenter-web.eastmoney.com/api/data/v1/get"

    # 只取变动最大的 Top 50（变动小的无信号价值）
    TOP_N = 50

    def collect(self) -> list[Signal]:
        signals = []
        today = datetime.now().strftime("%Y-%m-%d")

        # 融资净买入 Top 50（看涨信号）
        signals.extend(self._fetch_margin_top(trade_date=today, direction="buy"))
        # 融券净卖出 Top 50（看跌信号）— 如果接口支持
        signals.extend(self._fetch_margin_top(trade_date=today, direction="sell"))

        return signals

    def _fetch_margin_top(self, trade_date: str, direction: str) -> list[Signal]:
        """获取融资/融券变动排名"""
        # 融资净买入排序 or 融券余量增加排序
        sort_col = "RZJME" if direction == "buy" else "RQMCL"
        sort_type = -1  # 降序

        try:
            resp = httpx.get(
                self.API_URL,
                params={
                    "reportName": "RPTA_WEB_RZRQ_GGMX",
                    "columns": "ALL",
                    "filter": f"(date='{trade_date}')",
                    "pageNumber": 1,
                    "pageSize": self.TOP_N,
                    "sortTypes": sort_type,
                    "sortColumns": sort_col,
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
            sig = self._to_signal(item, rank=i + 1, direction=direction, now=now)
            if sig:
                signals.append(sig)

        return signals

    def _to_signal(self, raw: dict, rank: int, direction: str, now: datetime) -> Optional[Signal]:
        # 尝试多种可能的字段名（东财接口字段名不完全统一）
        code = (
            raw.get("SCODE", "")
            or raw.get("SECURITY_CODE", "")
            or raw.get("SECUCODE", "")
        )
        name = (
            raw.get("SECNAME", "")
            or raw.get("SECURITY_NAME", "")
            or raw.get("SECURITY_NAME_ABBR", "")
        )
        if not code:
            return None

        symbol = code.split(".")[0] if "." in code else code

        # 融资净买入额（万元）
        rzjme = raw.get("RZJME", 0) or 0  # 融资净买入额
        rzye = raw.get("RZYE", 0) or 0  # 融资余额
        rzmre = raw.get("RZMRE", 0) or 0  # 融资买入额
        rzche = raw.get("RZCHE", 0) or 0  # 融资偿还额
        rqmcl = raw.get("RQMCL", 0) or 0  # 融券卖出量
        rqyl = raw.get("RQYL", 0) or 0  # 融券余量

        if direction == "buy":
            # 融资方向：净买入为正 = 看涨
            signal_value = rzjme
            if signal_value == 0:
                return None
            direction_label = "融资净买入" if signal_value > 0 else "融资净偿还"
            display_value = abs(signal_value) / 10000  # 亿元

            content = (
                f"[融资] {direction_label} {display_value:.2f}亿 | "
                f"融资余额 {rzye / 100000000:.2f}亿 | "
                f"买入 {rzmre / 10000:.2f}亿 偿还 {rzche / 10000:.2f}亿"
            )
            title = f"融资{direction_label}#{rank}: {name}({symbol}) {display_value:.2f}亿"
        else:
            # 融券方向：余量增加 = 看跌
            signal_value = rqmcl
            if signal_value == 0:
                return None
            direction_label = "融券卖出"
            display_value = signal_value / 10000  # 万股

            content = (
                f"[融券] 卖出 {signal_value:.0f}股 | "
                f"融券余量 {rqyl:.0f}股"
            )
            title = f"融券卖出#{rank}: {name}({symbol}) {display_value:.2f}万股"

        return Signal(
            id=f"margin:{direction}:{symbol}:{now.strftime('%Y%m%d')}",
            source=self.name,
            source_type=self.source_type,
            source_layer=self.source_layer,
            credibility=self.credibility,
            market="cn",
            title=title,
            content=content,
            published_at=now,
            sentiment_score=None,
            sentiment_label=None,
            symbols=[symbol],
            heat=abs(int(signal_value)),
            url=f"https://data.eastmoney.com/rzrq/detail/{symbol}.html",
        )
