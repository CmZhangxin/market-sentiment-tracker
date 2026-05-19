"""SignalStore CRUD tests"""
import os
import tempfile
from datetime import datetime

import pytest

from src.domain.signal import Signal
from src.store.db import get_db
from src.store.signal_store import SignalStore


@pytest.fixture
def store():
    """创建临时数据库的 SignalStore"""
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    conn = get_db(path)
    yield SignalStore(conn)
    conn.close()
    os.unlink(path)


def _make_signal(id: str = "cls:1", **kwargs) -> Signal:
    defaults = dict(
        id=id,
        source="财联社",
        source_type="news",
        source_layer="professional",
        credibility=1.0,
        market="cn",
        title="测试标题",
        content="测试内容",
        published_at=datetime(2026, 5, 18, 9, 0),
        sentiment_score=-0.5,
        sentiment_label="bearish",
        symbols=["600519"],
        heat=100,
        url="https://example.com",
    )
    defaults.update(kwargs)
    return Signal(**defaults)


def test_save_and_get(store: SignalStore):
    sig = _make_signal()
    store.save(sig)
    result = store.get_by_id("cls:1")
    assert result is not None
    assert result.id == "cls:1"
    assert result.source_layer == "professional"
    assert result.credibility == 1.0
    assert result.sentiment_score == -0.5
    assert result.symbols == ["600519"]


def test_save_batch_dedup(store: SignalStore):
    signals = [_make_signal("cls:1"), _make_signal("cls:2"), _make_signal("cls:1")]
    count = store.save_batch(signals)
    assert count == 2  # cls:1 去重


def test_get_recent(store: SignalStore):
    for i in range(5):
        store.save(_make_signal(f"cls:{i}"))
    results = store.get_recent(limit=3)
    assert len(results) == 3


def test_get_by_source_layer(store: SignalStore):
    store.save(_make_signal("cls:1", source_layer="professional"))
    store.save(_make_signal("wb:1", source="微博", source_layer="public"))
    pro = store.get_by_source_layer("professional")
    pub = store.get_by_source_layer("public")
    assert len(pro) == 1
    assert len(pub) == 1
    assert pro[0].source == "财联社"
    assert pub[0].source == "微博"
