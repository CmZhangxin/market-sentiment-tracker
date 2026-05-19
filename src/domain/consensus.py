"""Consensus 领域模型 — 共识度量"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ConsensusLayer:
    """单层共识度量（专业层 or 大众层）"""
    direction: float = 0.0      # -1~+1 加权均值
    strength: float = 0.0       # 0~100 30日百分位排名
    coherence: float = 0.0      # 0~1 共识熵归一化


@dataclass
class Consensus:
    """完整共识指标（分层 + 综合）"""
    professional: ConsensusLayer = field(default_factory=ConsensusLayer)
    public: ConsensusLayer = field(default_factory=ConsensusLayer)
    overall_direction: float = 0.0
    overall_strength: float = 0.0
    overall_coherence: float = 0.0
    stage: str = "forming"      # forming/strengthening/peak/diverging/collapsing

    @property
    def label(self) -> str:
        if self.overall_coherence < 0.4:
            return "高度分歧"
        if self.overall_direction > 0.3:
            return "看涨共识"
        if self.overall_direction < -0.3:
            return "看跌共识"
        return "中性/弱共识"
