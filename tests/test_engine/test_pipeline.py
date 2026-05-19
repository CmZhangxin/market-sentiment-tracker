"""Pipeline integration test（使用 mock collector）"""
import os
import tempfile
from datetime import datetime
from unittest.mock import MagicMock, patch

import pytest

from src.domain.signal import Signal
from src.engine.pipeline import Pipeline
from src.store.db import get_db
from src.store.signal_store import SignalStore


def _fake_signal(id: str = "test:1") -> Signal:
    return Signal(
        id=id,
        source="测试源",
        source_type="news",
        source_layer="professional",
        credibility=1.0,
        market="cn",
        title="测试新闻标题",
        content="测试内容",
        published_at=datetime(2026, 5, 18, 9, 0),
        sentiment_score=None,
        sentiment_label=None,
        symbols=["600519"],
        heat=50,
        url=None,
    )


@pytest.fixture
def tmp_db():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    yield path
    os.unlink(path)


def test_pipeline_collect_and_store(tmp_db):
    """Pipeline 应该采集信号、NLP标注、写入数据库"""
    # Mock collector
    mock_collector = MagicMock()
    mock_collector.name = "测试源"
    mock_collector.is_available.return_value = True
    mock_collector.schedule = "5min"
    mock_collector.collect.return_value = [
        _fake_signal("test:1"),
        _fake_signal("test:2"),
    ]

    # Mock registry
    with patch("src.engine.pipeline.registry") as mock_registry:
        mock_registry.get_available.return_value = [mock_collector]
        mock_registry.collect_all.return_value = [
            _fake_signal("test:1"),
            _fake_signal("test:2"),
        ]

        pipeline = Pipeline(db_path=tmp_db)
        result = pipeline.run()

    assert result.total_collected == 2
    assert result.new_stored >= 2

    # 验证数据确实写入了数据库
    conn = get_db(tmp_db)
    store = SignalStore(conn)
    signals = store.get_recent(limit=10)
    assert len(signals) == 2
    conn.close()


def test_pipeline_dedup(tmp_db):
    """重复运行不应重复入库"""
    with patch("src.engine.pipeline.registry") as mock_registry:
        mock_registry.collect_all.return_value = [_fake_signal("test:same")]

        pipeline = Pipeline(db_path=tmp_db)
        r1 = pipeline.run()
        r2 = pipeline.run()

    assert r1.new_stored == 1
    assert r2.new_stored == 0
