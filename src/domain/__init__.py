"""领域模型层 — 纯数据结构，无 IO 依赖"""

from .signal import Signal
from .event import Event
from .consensus import Consensus, ConsensusLayer
from .alert import Alert

__all__ = ["Signal", "Event", "Consensus", "ConsensusLayer", "Alert"]
