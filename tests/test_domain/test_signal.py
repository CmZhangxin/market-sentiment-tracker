"""Signal domain model tests"""
from datetime import datetime

from src.domain.signal import Signal


def test_signal_creation():
    sig = Signal(
        id="cls:12345",
        source="财联社",
        source_type="news",
        source_layer="professional",
        credibility=1.0,
        market="cn",
        title="茅台宣布第三次调价",
        content="贵州茅台今日公告...",
        published_at=datetime(2026, 5, 18, 9, 0),
        sentiment_score=None,
        sentiment_label=None,
        symbols=["600519"],
        heat=100,
        url="https://example.com/123",
    )
    assert sig.id == "cls:12345"
    assert sig.source_layer == "professional"
    assert sig.credibility == 1.0
    assert sig.sentiment_score is None


def test_signal_defaults():
    sig = Signal(
        id="test:1",
        source="test",
        source_type="news",
        source_layer="professional",
        credibility=0.5,
        market="cn",
        title="test",
        content=None,
        published_at=datetime.now(),
        sentiment_score=None,
        sentiment_label=None,
        symbols=[],
        heat=0,
        url=None,
    )
    assert sig.symbols == []
    assert sig.content is None
