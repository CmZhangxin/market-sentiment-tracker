"""采集→NLP标注→入库 流水线"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Optional

from src.collectors import registry
from src.domain.signal import Signal
from src.store.db import get_db
from src.store.signal_store import SignalStore

logger = logging.getLogger(__name__)


@dataclass
class PipelineResult:
    """流水线执行结果"""
    total_collected: int = 0
    new_stored: int = 0
    nlp_analyzed: int = 0
    errors: list[str] = field(default_factory=list)


class Pipeline:
    """
    核心流水线：采集 → NLP标注 → 入库。

    每次 run() 执行一个完整的采集周期。
    """

    def __init__(self, db_path: Optional[str] = None, schedule: Optional[str] = None):
        self.db_path = db_path
        self.schedule = schedule

    def run(self) -> PipelineResult:
        """执行流水线，返回结果统计"""
        result = PipelineResult()

        # 1. 采集
        signals = self._collect()
        result.total_collected = len(signals)

        if not signals:
            logger.info("本次无新信号")
            return result

        # 2. NLP 标注
        self._analyze(signals)
        result.nlp_analyzed = sum(1 for s in signals if s.sentiment_score is not None)

        # 3. 入库
        conn = get_db(self.db_path)
        try:
            store = SignalStore(conn)
            result.new_stored = store.save_batch(signals)
        finally:
            conn.close()

        logger.info(
            f"流水线完成: 采集={result.total_collected}, "
            f"NLP标注={result.nlp_analyzed}, "
            f"新入库={result.new_stored}"
        )
        return result

    def _collect(self) -> list[Signal]:
        """执行采集"""
        if self.schedule:
            return registry.collect_all(schedule=self.schedule)
        return registry.collect_all()

    def _analyze(self, signals: list[Signal]):
        """NLP 情绪标注（尽力而为，失败不阻断）"""
        try:
            from src.analyzer import SentimentAnalyzer
            analyzer = SentimentAnalyzer()
            for sig in signals:
                if sig.sentiment_score is not None:
                    continue
                try:
                    text = sig.title + (" " + sig.content if sig.content else "")
                    result = analyzer.analyze(text)
                    # 映射到 [-1, +1]
                    sig.sentiment_score = result.score / 100.0
                    sig.sentiment_label = result.label
                except Exception as e:
                    logger.debug(f"NLP 分析失败 [{sig.id}]: {e}")
        except ImportError:
            logger.warning("SentimentAnalyzer 不可用，跳过 NLP 标注")
