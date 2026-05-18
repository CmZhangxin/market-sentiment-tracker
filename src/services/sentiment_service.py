"""Sentiment scoring service"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Optional

from ..models import SentimentScore, SentimentTrend, SectorSentiment
from ..sources import registry
from ..analyzer import SentimentAnalyzer
from ..cache import cache


class SentimentService:
    """情绪评分与趋势服务"""

    def __init__(self):
        self.analyzer = SentimentAnalyzer()

    @cache(ttl=300)
    def get_score(self, symbol: str) -> SentimentScore:
        """获取某只股票的综合市场情绪评分"""
        from .news_service import NewsService
        from .social_service import SocialService

        news_svc = NewsService()
        social_svc = SocialService()

        # News sentiment
        articles = news_svc.get_by_stock(symbol=symbol, limit=30)
        news_scores = [a.sentiment_score for a in articles if a.sentiment_score is not None]
        news_score = sum(news_scores) / len(news_scores) if news_scores else 0.0

        # Social sentiment
        social_data = social_svc.get_mood_distribution(symbol=symbol)
        total = social_data.bullish + social_data.bearish + social_data.neutral
        if total > 0:
            social_score = ((social_data.bullish - social_data.bearish) / total) * 100
        else:
            social_score = 0.0

        # Composite score (weighted)
        # News: 50%, Social: 35%, Analyst: 15%
        analyst_score = 0.0  # Placeholder for analyst consensus
        composite = news_score * 0.5 + social_score * 0.35 + analyst_score * 0.15
        composite = max(-100, min(100, composite))

        return SentimentScore(
            symbol=symbol,
            symbol_name=self._get_symbol_name(symbol),
            score=int(composite),
            news_score=news_score,
            news_count=len(news_scores),
            social_score=social_score,
            social_count=total,
            analyst_score=analyst_score,
            updated_at=datetime.now(),
        )

    def get_trend(self, symbol: str, period: str = "30d") -> list[SentimentTrend]:
        """查看情绪随时间变化趋势"""
        days = {"7d": 7, "30d": 30, "90d": 90}.get(period, 30)

        # In production, this would query historical data from DB
        # For now, we aggregate from cached daily snapshots
        trends: list[SentimentTrend] = []
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)

        # Query historical sentiment from storage
        from ..storage import sentiment_store
        raw_data = sentiment_store.get_daily_scores(symbol=symbol, start=start_date, end=end_date)

        for entry in raw_data:
            trends.append(SentimentTrend(
                date=entry["date"],
                score=entry["score"],
                news_count=entry.get("news_count", 0),
                social_count=entry.get("social_count", 0),
            ))

        return trends

    def get_sector_sentiment(self, market: str) -> list[SectorSentiment]:
        """按行业板块聚合情绪"""
        from ..sources import registry

        sector_source = registry.get_sector_source(market)
        if not sector_source:
            return []

        sectors = sector_source.fetch_sectors(market=market)
        results: list[SectorSentiment] = []

        for sec in sectors:
            # Aggregate sentiment for each sector
            articles = []
            for source in registry.get_sources_for_market(market, source_type="news"):
                try:
                    raw = source.search(query=sec.name, limit=10)
                    articles.extend(raw)
                except Exception:
                    continue

            scores = []
            for a in articles:
                if not a.sentiment_score:
                    result = self.analyzer.analyze(a.title)
                    a.sentiment_score = result.score
                scores.append(a.sentiment_score)

            avg_score = sum(scores) / len(scores) if scores else 0
            results.append(SectorSentiment(
                name=sec.name,
                score=int(avg_score),
                trend=sec.trend_direction,
                heat_level=min(5, len(articles) // 3),
                stock_count=sec.stock_count,
            ))

        results.sort(key=lambda x: x.score, reverse=True)
        return results

    def _get_symbol_name(self, symbol: str) -> str:
        """获取股票名称"""
        from ..sources import registry
        return registry.resolve_symbol_name(symbol) or symbol
