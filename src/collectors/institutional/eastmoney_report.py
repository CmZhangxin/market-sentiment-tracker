"""东方财富研报采集器（个股+行业+策略三合一）"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

import httpx

from src.collectors.base import BaseCollector
from src.domain.signal import Signal


class EastmoneyReportCollector(BaseCollector):
    """
    东方财富研报采集器。

    覆盖三类研报：
    - 个股研报 (qType=0)：评级+目标价，直接关联个股
    - 行业研报 (qType=1)：行业评级+趋势，反映板块共识
    - 策略/宏观 (qType=2)：市场方向判断

    数据特点：机构分析师观点，高可信度，日频。
    """

    name = "东方财富研报"
    source_type = "report"
    source_layer = "institutional"
    credibility = 1.0
    market = ["cn"]
    schedule = "daily"

    API_URL = "https://reportapi.eastmoney.com/report/list"

    # 三类研报配置
    REPORT_TYPES = [
        {"qType": 0, "label": "个股", "pageSize": 30},
        {"qType": 1, "label": "行业", "pageSize": 20},
        {"qType": 2, "label": "策略", "pageSize": 10},
    ]

    def collect(self) -> list[Signal]:
        all_signals = []
        today = datetime.now().strftime("%Y-%m-%d")

        for rt in self.REPORT_TYPES:
            signals = self._fetch_type(rt, today)
            all_signals.extend(signals)

        return all_signals

    def _fetch_type(self, report_type: dict, today: str) -> list[Signal]:
        """采集某一类研报"""
        try:
            resp = httpx.get(
                self.API_URL,
                params={
                    "industryCode": "*",
                    "pageSize": report_type["pageSize"],
                    "industry": "*",
                    "rating": "*",
                    "ratingChange": "*",
                    "beginTime": today,
                    "endTime": today,
                    "pageNo": 1,
                    "fields": "",
                    "qType": report_type["qType"],
                    "orgCode": "",
                    "rcode": "",
                },
                timeout=15,
            )
            resp.raise_for_status()
            data = resp.json()
        except Exception:
            return []

        items = data.get("data", []) or []
        signals = []
        for item in items:
            sig = self._to_signal(item, report_type["label"])
            if sig:
                signals.append(sig)
        return signals

    def _to_signal(self, raw: dict, report_label: str) -> Optional[Signal]:
        title = raw.get("title", "")
        if not title:
            return None

        # 提取股票/行业信息
        stock_name = raw.get("stockName", "")
        stock_code = raw.get("stockCode", "")
        industry_name = raw.get("industryName", "")
        symbols = [stock_code] if stock_code else []

        # 解析时间
        pub_date = raw.get("publishDate", "")
        try:
            published_at = datetime.strptime(pub_date[:19], "%Y-%m-%d %H:%M:%S") if pub_date else datetime.now()
        except ValueError:
            published_at = datetime.now()

        # 构建内容（券商+评级+行业）
        rating = raw.get("emRatingName", "")
        org = raw.get("orgSName", "")
        content_parts = [f"[{org}]"]
        if rating:
            content_parts.append(f"评级: {rating}")
        if industry_name:
            content_parts.append(f"行业: {industry_name}")
        content_parts.append(f"类型: {report_label}研报")
        content = " | ".join(content_parts)

        # 标题增加上下文
        if stock_name:
            display_title = f"[{report_label}] {title} - {stock_name}"
        elif industry_name:
            display_title = f"[{report_label}] {title} ({industry_name})"
        else:
            display_title = f"[{report_label}] {title}"

        return Signal(
            id=f"em_report:{report_label}:{raw.get('infoCode', '')}",
            source=self.name,
            source_type=self.source_type,
            source_layer=self.source_layer,
            credibility=self.credibility,
            market="cn",
            title=display_title[:200],
            content=content,
            published_at=published_at,
            sentiment_score=None,
            sentiment_label=None,
            symbols=symbols,
            heat=0,
            url=None,
        )
