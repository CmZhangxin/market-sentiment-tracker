"""Signal 领域模型 — 数据采集的最小单元"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class Signal:
    """
    一条原始信号，来自任意数据源。

    这是系统的基础数据单元，所有采集器的输出都标准化为 Signal。
    """
    id: str                             # 唯一标识："{source_key}:{原始id}"
    source: str                         # 数据源名称（"财联社" / "东方财富"）
    source_type: str                    # news / rank / hot_search / kol / report
    source_layer: str                   # "institutional" / "trader" / "media" / "public"
    credibility: float                  # 来源可信度权重 0~1
    market: str                         # cn / hk
    title: str                          # 标题
    content: Optional[str]              # 正文（可为空）
    published_at: datetime              # 发布时间
    sentiment_score: Optional[float]    # -1 ~ +1（NLP 标注后填充）
    sentiment_label: Optional[str]      # bullish / bearish / neutral / uncertain
    symbols: list[str] = field(default_factory=list)  # 关联股票代码
    heat: int = 0                       # 热度值
    url: Optional[str] = None           # 原文链接
