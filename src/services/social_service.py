"""Social media sentiment service"""

from __future__ import annotations

from ..models import SocialHotStock, MoodDistribution, TrendingTopic
from ..sources import registry
from ..analyzer import SentimentAnalyzer
from ..cache import cache


class SocialService:
    """社交媒体情绪分析服务"""

    def __init__(self):
        self.analyzer = SentimentAnalyzer()

    @cache(ttl=180)
    def get_hot_stocks(self, market: str, limit: int = 20) -> list[SocialHotStock]:
        """社交媒体讨论热度排行"""
        sources = registry.get_sources_for_market(market, source_type="social")
        all_mentions: dict[str, SocialHotStock] = {}

        for source in sources:
            try:
                hot_list = source.fetch_hot_stocks(market=market, limit=limit * 2)
                for item in hot_list:
                    if item.symbol in all_mentions:
                        # Merge counts
                        existing = all_mentions[item.symbol]
                        existing.mention_count += item.mention_count
                        existing.keywords = list(set(existing.keywords + item.keywords))[:5]
                    else:
                        all_mentions[item.symbol] = item
            except Exception:
                continue

        # Score sentiment for each stock
        results = list(all_mentions.values())
        for item in results:
            if item.sentiment_score == 0 and item.keywords:
                text = " ".join(item.keywords)
                score = self.analyzer.analyze(text)
                item.sentiment_score = int(score.score)

        results.sort(key=lambda x: x.mention_count, reverse=True)
        return results[:limit]

    @cache(ttl=120)
    def get_mood_distribution(self, symbol: str) -> MoodDistribution:
        """某只股票的社交媒体情绪分布"""
        market = self._detect_market(symbol)
        sources = registry.get_sources_for_market(market, source_type="social")

        total_bullish = 0
        total_bearish = 0
        total_neutral = 0
        source_names: list[str] = []

        for source in sources:
            try:
                posts = source.fetch_posts_by_symbol(symbol=symbol, limit=100)
                source_names.append(source.name)

                for post in posts:
                    if post.sentiment:
                        label = post.sentiment
                    else:
                        result = self.analyzer.analyze(post.content)
                        label = result.label

                    if label == "bullish":
                        total_bullish += 1
                    elif label == "bearish":
                        total_bearish += 1
                    else:
                        total_neutral += 1
            except Exception:
                continue

        return MoodDistribution(
            symbol=symbol,
            symbol_name=self._get_symbol_name(symbol),
            bullish=total_bullish,
            bearish=total_bearish,
            neutral=total_neutral,
            sources=source_names,
        )

    @cache(ttl=300)
    def get_trending_topics(self, market: str, limit: int = 10) -> list[TrendingTopic]:
        """当前投资热门话题/概念"""
        sources = registry.get_sources_for_market(market, source_type="social")
        all_topics: dict[str, TrendingTopic] = {}

        for source in sources:
            try:
                topics = source.fetch_trending_topics(market=market, limit=limit * 2)
                for t in topics:
                    if t.topic in all_topics:
                        all_topics[t.topic].mention_count += t.mention_count
                    else:
                        all_topics[t.topic] = t
            except Exception:
                continue

        results = list(all_topics.values())
        for t in results:
            if t.sentiment_score == 0:
                score = self.analyzer.analyze(t.topic)
                t.sentiment_score = int(score.score)

        results.sort(key=lambda x: x.mention_count, reverse=True)
        return results[:limit]

    def _detect_market(self, symbol: str) -> str:
        symbol = symbol.upper()
        if symbol.startswith("SH") or symbol.startswith("SZ"):
            return "cn"
        if symbol.startswith("HK") or (symbol.isdigit() and len(symbol) == 5):
            return "hk"
        if symbol.isdigit() and len(symbol) == 6:
            return "cn"
        return "us"

    def _get_symbol_name(self, symbol: str) -> str:
        from ..sources import registry
        return registry.resolve_symbol_name(symbol) or symbol
