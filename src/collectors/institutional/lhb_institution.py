"""龙虎榜机构席位采集器 — 机构真金白银的方向信号"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

import httpx

from src.collectors.base import BaseCollector
from src.domain.signal import Signal


class LhbInstitutionCollector(BaseCollector):
    """
    龙虎榜机构席位买卖采集器。

    数据特点：
    - 龙虎榜中"机构专用"席位的买卖数据
    - 上榜本身 = 异动信号（涨跌幅/换手率/偏离值触发）
    - 机构席位净买入 = 最硬的方向性信号（真金白银操作）
    - 日频，收盘后约 18:00 更新
    - 每日约 20-50 只股票上榜，其中含机构席位的约 10-30 只

    来源：东方财富数据中心 — 龙虎榜机构买卖每日统计
    """

    name = "龙虎榜机构"
    source_type = "rank"
    source_layer = "institutional"
    credibility = 0.95
    market = ["cn"]
    schedule = "daily"

    API_URL = "https://datacenter-web.eastmoney.com/api/data/v1/get"

    def collect(self) -> list[Signal]:
        today = datetime.now().strftime("%Y-%m-%d")
        return self._fetch_institution_trades(today)

    def _fetch_institution_trades(self, trade_date: str) -> list[Signal]:
        """获取当日龙虎榜机构买卖数据"""
        try:
            resp = httpx.get(
                self.API_URL,
                params={
                    "reportName": "RPT_ORGANIZATION_TRADE_DETAILS",
                    "columns": "ALL",
                    "filter": f"(TRADE_DATE='{trade_date}')",
                    "pageNumber": 1,
                    "pageSize": 50,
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
            # 备选：尝试龙虎榜每日详情接口
            return self._fetch_lhb_detail(trade_date)

        result = data.get("result", {})
        if not result:
            return self._fetch_lhb_detail(trade_date)

        items = result.get("data", []) or []
        signals = []
        now = datetime.now()

        for i, item in enumerate(items):
            sig = self._to_signal_org(item, rank=i + 1, now=now)
            if sig:
                signals.append(sig)

        return signals

    def _fetch_lhb_detail(self, trade_date: str) -> list[Signal]:
        """备选：从龙虎榜每日详情中提取含机构席位的条目"""
        try:
            resp = httpx.get(
                self.API_URL,
                params={
                    "reportName": "RPT_DAILYBILLBOARD_DETAILSNEW",
                    "columns": "ALL",
                    "filter": f"(TRADE_DATE='{trade_date}')",
                    "pageNumber": 1,
                    "pageSize": 80,
                    "sortTypes": -1,
                    "sortColumns": "CHANGE_RATE",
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
            # 筛选含机构席位的条目
            buy_organ = item.get("BUY_ORGAN_NUM", 0) or 0
            sell_organ = item.get("SELL_ORGAN_NUM", 0) or 0
            if buy_organ == 0 and sell_organ == 0:
                continue

            sig = self._to_signal_detail(item, now=now, buy_organ=buy_organ, sell_organ=sell_organ)
            if sig:
                signals.append(sig)

        return signals

    def _to_signal_org(self, raw: dict, rank: int, now: datetime) -> Optional[Signal]:
        """从机构买卖统计接口解析"""
        code = raw.get("SECURITY_CODE", "") or raw.get("SECUCODE", "")
        name = raw.get("SECURITY_NAME", "") or raw.get("SECURITY_NAME_ABBR", "")
        if not code:
            return None

        symbol = code.split(".")[0] if "." in code else code

        # 机构净买入金额（万元）
        buy_amt = raw.get("BUY_AMT", 0) or raw.get("ORGAN_BUY_AMT", 0) or 0
        sell_amt = raw.get("SELL_AMT", 0) or raw.get("ORGAN_SELL_AMT", 0) or 0
        net_buy = buy_amt - sell_amt

        # 机构席位数
        buy_count = raw.get("BUY_ORGAN_NUM", 0) or raw.get("BUY_TIMES", 0) or 0
        sell_count = raw.get("SELL_ORGAN_NUM", 0) or raw.get("SELL_TIMES", 0) or 0

        # 涨跌幅
        change_rate = raw.get("CHANGE_RATE", 0) or raw.get("CLOSE_PRICE_CHANGE", 0) or 0

        direction_label = "机构净买" if net_buy > 0 else "机构净卖"
        net_display = abs(net_buy) / 10000  # 亿元

        content = (
            f"[龙虎榜] {direction_label} {net_display:.2f}亿 | "
            f"机构买{buy_count}席 卖{sell_count}席 | "
            f"涨跌幅 {change_rate:.2f}%"
        )

        return Signal(
            id=f"lhb_org:{symbol}:{now.strftime('%Y%m%d')}",
            source=self.name,
            source_type=self.source_type,
            source_layer=self.source_layer,
            credibility=self.credibility,
            market="cn",
            title=f"龙虎榜{direction_label}#{rank}: {name}({symbol}) {net_display:.2f}亿",
            content=content,
            published_at=now,
            sentiment_score=None,
            sentiment_label=None,
            symbols=[symbol],
            heat=abs(int(net_buy)),
            url=f"https://data.eastmoney.com/stock/lhb/detail/{symbol}.html",
        )

    def _to_signal_detail(self, raw: dict, now: datetime, buy_organ: int, sell_organ: int) -> Optional[Signal]:
        """从龙虎榜每日详情接口解析（备选路径）"""
        code = raw.get("SECURITY_CODE", "") or raw.get("SECUCODE", "")
        name = raw.get("SECURITY_NAME", "") or raw.get("SECURITY_NAME_ABBR", "")
        if not code:
            return None

        symbol = code.split(".")[0] if "." in code else code

        change_rate = raw.get("CHANGE_RATE", 0) or 0
        turnover_rate = raw.get("TURNOVERRATE", 0) or 0
        reason = raw.get("EXPLANATION", "") or ""

        # 机构多于卖方=看涨信号
        direction_label = "机构偏买" if buy_organ > sell_organ else "机构偏卖"

        content = (
            f"[龙虎榜] {reason} | "
            f"机构买{buy_organ}席 卖{sell_organ}席 | "
            f"涨跌 {change_rate:.2f}% | 换手 {turnover_rate:.2f}%"
        )

        return Signal(
            id=f"lhb_detail:{symbol}:{now.strftime('%Y%m%d')}",
            source=self.name,
            source_type=self.source_type,
            source_layer=self.source_layer,
            credibility=self.credibility,
            market="cn",
            title=f"龙虎榜{direction_label}: {name}({symbol}) 买{buy_organ}卖{sell_organ}",
            content=content,
            published_at=now,
            sentiment_score=None,
            sentiment_label=None,
            symbols=[symbol],
            heat=abs(int(change_rate * 100)),  # 涨跌幅作为热度代理
            url=f"https://data.eastmoney.com/stock/lhb/detail/{symbol}.html",
        )
