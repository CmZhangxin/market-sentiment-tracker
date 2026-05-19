"""Alert 领域模型 — 异动预警"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Alert:
    """一条异动预警"""
    id: str
    event_id: str
    alert_type: str         # heat_surge / sentiment_shift / cross_platform / consensus_polarize
    severity: str = "medium"  # high / medium / low
    message: str = ""
    triggered_at: datetime = field(default_factory=datetime.now)
    data: dict = field(default_factory=dict)
