"""数据采集器抽象基类"""

from __future__ import annotations

from abc import ABC, abstractmethod

from src.domain.signal import Signal


class BaseCollector(ABC):
    """
    数据采集器基类。

    每个数据源实现一个 Collector，职责：
    1. 从外部 API 拉取原始数据
    2. 转换为标准 Signal 列表
    """

    name: str               # "财联社" / "东方财富人气榜"
    source_type: str        # "news" / "rank" / "hot_search" / "kol" / "report"
    source_layer: str       # "professional" / "public"
    credibility: float      # 来源可信度 0~1
    market: list[str]       # ["cn"] / ["cn", "hk"]
    schedule: str           # "5min" / "30min" / "daily"

    @abstractmethod
    def collect(self) -> list[Signal]:
        """采集并返回标准化信号列表"""
        ...

    def is_available(self) -> bool:
        """检查是否可用（凭证是否配置等）"""
        return True
