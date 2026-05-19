"""数据采集器注册中心"""

from __future__ import annotations

import logging
from typing import Optional

from .base import BaseCollector
from src.domain.signal import Signal

logger = logging.getLogger(__name__)


class CollectorRegistry:
    """采集器注册中心 — 管理所有采集器实例"""

    def __init__(self):
        self._collectors: list[BaseCollector] = []

    def register(self, collector: BaseCollector):
        """注册采集器"""
        self._collectors.append(collector)
        logger.debug(f"Registered collector: {collector.name}")

    def get_available(self) -> list[BaseCollector]:
        """获取所有当前可用的采集器"""
        return [c for c in self._collectors if c.is_available()]

    def get_by_schedule(self, schedule: str) -> list[BaseCollector]:
        """获取某个频率下的所有可用采集器"""
        return [
            c for c in self._collectors
            if c.schedule == schedule and c.is_available()
        ]

    def get_by_layer(self, layer: str) -> list[BaseCollector]:
        """获取某个层级的所有可用采集器"""
        return [
            c for c in self._collectors
            if c.source_layer == layer and c.is_available()
        ]

    def collect_all(self, schedule: Optional[str] = None) -> list[Signal]:
        """执行采集，返回合并后的信号列表"""
        collectors = (
            self.get_by_schedule(schedule) if schedule
            else self.get_available()
        )
        all_signals: list[Signal] = []
        for collector in collectors:
            try:
                signals = collector.collect()
                all_signals.extend(signals)
                logger.info(f"[{collector.name}] 采集 {len(signals)} 条信号")
            except Exception as e:
                logger.warning(f"[{collector.name}] 采集失败: {e}")
        return all_signals


# 全局注册中心实例
registry = CollectorRegistry()

# ===== L1 机构研判层 =====
from .institutional.eastmoney_report import EastmoneyReportCollector
from .institutional.northbound_flow import NorthboundFlowCollector
from .institutional.lhb_institution import LhbInstitutionCollector
from .institutional.margin_trading import MarginTradingCollector
registry.register(EastmoneyReportCollector())
registry.register(NorthboundFlowCollector())
registry.register(LhbInstitutionCollector())
registry.register(MarginTradingCollector())

# ===== L2 活跃交易者层 =====
from .trader.tonghuashun_hot import TonghuashunHotCollector
from .trader.eastmoney_rank import EastmoneyRankCollector
from .trader.xueqiu import XueqiuCollector
from .trader.futu import FutuCollector
registry.register(TonghuashunHotCollector())
registry.register(EastmoneyRankCollector())
registry.register(XueqiuCollector())
registry.register(FutuCollector())

# ===== L3 财经媒体层 =====
from .media.cls import ClsCollector
from .media.eastmoney_news import EastmoneyNewsCollector
from .media.sina724 import Sina724Collector
from .media.jin10 import Jin10Collector
from .media.wallstreetcn import WallstreetcnCollector
registry.register(ClsCollector())
registry.register(EastmoneyNewsCollector())
registry.register(Sina724Collector())
registry.register(Jin10Collector())
registry.register(WallstreetcnCollector())

# ===== L4 大众舆论层 =====
from .public.weibo_hot import WeiboHotCollector
from .public.xiaohongshu import XiaohongshuCollector
registry.register(WeiboHotCollector())
registry.register(XiaohongshuCollector())
