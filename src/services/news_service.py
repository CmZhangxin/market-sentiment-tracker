"""News aggregation service - orchestrates multiple data sources"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from ..models import Article
from ..sources import registry
from ..analyzer import SentimentAnalyzer


class NewsService:
    """新闻聚合服务 - 从多数据源拉取新闻并进行情绪标注"""

    def __init__(self):
        self.analyzer = SentimentAnalyzer()

    def get_latest(self, market: str, limit: int = 20) -> list[Article]:
        """获取指定市场最新新闻"""
        sources = registry.get_sources_for_market(market, source_type="news")
        articles: list[Article] = []

        for source in sources:
            try:
                raw = source.fetch_latest(market=market, limit=limit)
                articles.extend(raw)
            except Exception as e:
                registry.report_error(source.name, str(e))
                continue

        # Deduplicate by title similarity
        articles = self._deduplicate(articles)

        # Sentiment analysis
        for article in articles:
            if not article.sentiment:
                score = self.analyzer.analyze(article.title + " " + (article.summary or ""))
                article.sentiment = score.label
                article.sentiment_score = score.score
                article.sentiment_label = score.label_zh

        # Sort by time descending
        articles.sort(key=lambda a: a.published_at, reverse=True)
        return articles[:limit]

    def get_by_stock(self, symbol: str, limit: int = 15) -> list[Article]:
        """按股票代码筛选相关新闻"""
        market = self._detect_market(symbol)
        sources = registry.get_sources_for_market(market, source_type="news")
        articles: list[Article] = []

        for source in sources:
            try:
                raw = source.fetch_by_symbol(symbol=symbol, limit=limit)
                articles.extend(raw)
            except Exception:
                continue

        for article in articles:
            if not article.sentiment:
                score = self.analyzer.analyze(article.title + " " + (article.summary or ""))
                article.sentiment = score.label
                article.sentiment_score = score.score
                article.sentiment_label = score.label_zh

        articles.sort(key=lambda a: a.published_at, reverse=True)
        return articles[:limit]

    def search(self, query: str, market: Optional[str] = None, limit: int = 20) -> list[Article]:
        """通过关键词搜索新闻"""
        if market:
            sources = registry.get_sources_for_market(market, source_type="news")
        else:
            sources = registry.get_all_news_sources()

        articles: list[Article] = []
        for source in sources:
            try:
                raw = source.search(query=query, limit=limit)
                articles.extend(raw)
            except Exception:
                continue

        for article in articles:
            if not article.sentiment:
                score = self.analyzer.analyze(article.title + " " + (article.summary or ""))
                article.sentiment = score.label
                article.sentiment_score = score.score
                article.sentiment_label = score.label_zh

        articles.sort(key=lambda a: a.published_at, reverse=True)
        return articles[:limit]

    def get_by_sentiment(self, sentiment: str, market: str, limit: int = 20) -> list[Article]:
        """根据情绪标签筛选新闻"""
        all_articles = self.get_latest(market=market, limit=limit * 3)
        filtered = [a for a in all_articles if a.sentiment == sentiment]
        return filtered[:limit]

    def get_detail(self, news_id: str) -> Optional[Article]:
        """获取新闻详情"""
        source_name, raw_id = news_id.split(":", 1) if ":" in news_id else (None, news_id)
        source = registry.get_source(source_name) if source_name else None

        if source:
            article = source.fetch_detail(raw_id)
            if article and not article.sentiment:
                score = self.analyzer.analyze(article.content or article.title)
                article.sentiment = score.label
                article.sentiment_score = score.score
                article.sentiment_label = score.label_zh
            return article
        return None

    def _detect_market(self, symbol: str) -> str:
        """根据股票代码格式推断市场"""
        symbol = symbol.upper()
        if symbol.startswith("SH") or symbol.startswith("SZ"):
            return "cn"
        if symbol.startswith("HK") or (symbol.isdigit() and len(symbol) == 5):
            return "hk"
        if symbol.isdigit() and len(symbol) == 6:
            return "cn"
        return "us"

    def _deduplicate(self, articles: list[Article]) -> list[Article]:
        """基于标题相似度去重"""
        seen_titles: set[str] = set()
        unique: list[Article] = []
        for a in articles:
            # Simple dedup by normalized title prefix
            key = a.title[:20].lower().strip()
            if key not in seen_titles:
                seen_titles.add(key)
                unique.append(a)
        return unique
