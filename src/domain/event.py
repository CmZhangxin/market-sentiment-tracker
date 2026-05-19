"""Event 领域模型 — 由多条 Signal 聚类而成的事件"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class Event:
    """一个市场事件（如"茅台年内第三次调价"）"""
    id: str
    topic: str                                  # 事件主题
    keywords: list[str] = field(default_factory=list)
    stage: str = "emerging"                     # emerging/fermenting/peak/declining/faded
    direction: str = "heating"                  # heating/stable/cooling
    first_seen: datetime = field(default_factory=datetime.now)
    peak_time: Optional[datetime] = None
    last_signal_at: datetime = field(default_factory=datetime.now)
    signal_count: int = 0
    platforms: list[str] = field(default_factory=list)
    propagation: dict[str, datetime] = field(default_factory=dict)
