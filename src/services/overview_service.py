"""Overview service"""

from __future__ import annotations

from ..models import MarketOverview
from ..cache import cache


class OverviewService:
    """市场概览服务"""

    @cache(ttl=300)
    def get_market_overview(self, market: str) -> MarketOverview:
        """市场整体情绪仪表盘"""
        from .sentiment_service import SentimentService
        from .social_service import SocialService
        from .news_service import NewsService
        from ..sources import registry

        news_svc = NewsService()
        social_svc = SocialService()
        sentiment_svc = SentimentService()

        # Get latest news sentiment
        articles = news_svc.get_latest(market=market, limit=50)
        news_scores = [a.sentiment_score for a in articles if a.sentiment_score is not None]
        news_sentiment = int(sum(news_scores) / len(news_scores)) if news_scores else 0

        # Get social sentiment
        hot_stocks = social_svc.get_hot_stocks(market=market, limit=50)
        social_scores = [s.sentiment_score for s in hot_stocks if s.sentiment_score != 0]
        social_sentiment = int(sum(social_scores) / len(social_scores)) if social_scores else 0

        # Overall composite
        overall = int(news_sentiment * 0.5 + social_sentiment * 0.4)  # flow_sentiment placeholder
        overall = max(-100, min(100, overall))

        # Top bullish/bearish
        scored_stocks = sorted(hot_stocks, key=lambda x: x.sentiment_score, reverse=True)
        top_bullish = scored_stocks[:5]
        top_bearish = scored_stocks[-5:][::-1] if len(scored_stocks) >= 5 else []

        # Sector sentiment
        sectors = sentiment_svc.get_sector_sentiment(market=market)

        from datetime import datetime

        return MarketOverview(
            market=market,
            overall_score=overall,
            sentiment_label=self._score_to_label(overall),
            news_sentiment=news_sentiment,
            social_sentiment=social_sentiment,
            flow_sentiment=0,
            stock_count=len(hot_stocks),
            news_count=len(articles),
            social_count=sum(s.mention_count for s in hot_stocks),
            top_bullish=top_bullish,
            top_bearish=top_bearish,
            hot_sectors=sectors[:5],
            updated_at=datetime.now(),
        )

    def _score_to_label(self, score: int) -> str:
        if score >= 60:
            return "极度看涨"
        elif score >= 20:
            return "偏看涨"
        elif score >= -19:
            return "中性"
        elif score >= -59:
            return "偏看跌"
        else:
            return "极度看跌"
