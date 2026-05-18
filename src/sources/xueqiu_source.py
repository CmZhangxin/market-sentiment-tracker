"""雪球数据源 - 新闻 + 社交（覆盖A股/港股/美股）"""

from __future__ import annotations

import os
from datetime import datetime

import httpx

from . import BaseNewsSource, BaseSocialSource
from ..models import Article, SocialPost, SocialHotStock, TrendingTopic


class XueqiuNewsSource(BaseNewsSource):
    """雪球新闻数据源

    覆盖市场: A股、港股、美股
    数据类型: 新闻、公告、研报
    """

    name = "雪球"
    markets = ["cn", "hk", "us"]

    def __init__(self):
        cookie = os.getenv("SENTIMENT_XUEQIU_COOKIE", "")
        self.client = httpx.Client(
            headers={
                "User-Agent": "Mozilla/5.0",
                "Cookie": cookie,
                "Origin": "https://xueqiu.com",
            },
            timeout=10.0,
        )

    def fetch_latest(self, market: str, limit: int = 20) -> list[Article]:
        """获取最新新闻"""
        category_map = {"cn": "A股", "hk": "港股", "us": "美股"}
        try:
            resp = self.client.get(
                "https://xueqiu.com/statuses/hot/listV2.json",
                params={"since_id": -1, "max_id": -1, "size": limit},
            )
            resp.raise_for_status()
            data = resp.json()

            articles = []
            for item in data.get("items", []):
                original = item.get("original_status", item)
                articles.append(Article(
                    id=f"xq:{original.get('id', '')}",
                    title=original.get("title") or original.get("description", "")[:80],
                    source_name=self.name,
                    market=market,
                    published_at=datetime.fromtimestamp(
                        original.get("created_at", 0) / 1000
                    ),
                    summary=original.get("description", "")[:200],
                ))
            return articles
        except Exception as e:
            raise RuntimeError(f"XueqiuNewsSource error: {e}")

    def fetch_by_symbol(self, symbol: str, limit: int = 15) -> list[Article]:
        """按股票获取相关讨论"""
        xq_symbol = self._to_xueqiu_symbol(symbol)
        try:
            resp = self.client.get(
                f"https://xueqiu.com/statuses/stock_timeline.json",
                params={"symbol_id": xq_symbol, "count": limit, "source": "all"},
            )
            resp.raise_for_status()
            data = resp.json()

            articles = []
            for item in data.get("list", []):
                articles.append(Article(
                    id=f"xq:{item.get('id', '')}",
                    title=item.get("title") or item.get("text", "")[:80],
                    source_name=self.name,
                    market=self._detect_market(symbol),
                    published_at=datetime.fromtimestamp(
                        item.get("created_at", 0) / 1000
                    ),
                    summary=item.get("text", "")[:200],
                    related_symbols=[symbol],
                ))
            return articles
        except Exception:
            return []

    def search(self, query: str, limit: int = 20) -> list[Article]:
        """搜索"""
        try:
            resp = self.client.get(
                "https://xueqiu.com/search",
                params={"q": query, "count": limit, "type": "post"},
            )
            resp.raise_for_status()
            data = resp.json()

            articles = []
            for item in data.get("list", []):
                articles.append(Article(
                    id=f"xq:{item.get('id', '')}",
                    title=item.get("title") or item.get("text", "")[:80],
                    source_name=self.name,
                    market="cn",
                    published_at=datetime.fromtimestamp(
                        item.get("created_at", 0) / 1000
                    ),
                    summary=item.get("text", "")[:200],
                ))
            return articles
        except Exception:
            return []

    def _to_xueqiu_symbol(self, symbol: str) -> str:
        """转换为雪球股票代码格式"""
        symbol = symbol.upper()
        if symbol.startswith("SH") or symbol.startswith("SZ"):
            return symbol
        if symbol.isdigit() and len(symbol) == 6:
            if symbol.startswith("6") or symbol.startswith("9"):
                return f"SH{symbol}"
            return f"SZ{symbol}"
        if symbol.isdigit() and len(symbol) == 5:
            return symbol  # HK stock
        return symbol  # US stock ticker

    def _detect_market(self, symbol: str) -> str:
        symbol = symbol.upper()
        if symbol.startswith("SH") or symbol.startswith("SZ"):
            return "cn"
        if symbol.isdigit() and len(symbol) == 6:
            return "cn"
        if symbol.isdigit() and len(symbol) == 5:
            return "hk"
        return "us"


class XueqiuSocialSource(BaseSocialSource):
    """雪球社交数据源"""

    name = "雪球社区"
    markets = ["cn", "hk", "us"]

    def __init__(self):
        cookie = os.getenv("SENTIMENT_XUEQIU_COOKIE", "")
        self.client = httpx.Client(
            headers={
                "User-Agent": "Mozilla/5.0",
                "Cookie": cookie,
            },
            timeout=10.0,
        )

    def fetch_hot_stocks(self, market: str, limit: int = 20) -> list[SocialHotStock]:
        """获取雪球热门讨论股票"""
        try:
            market_type = {"cn": "12", "hk": "13", "us": "14"}.get(market, "12")
            resp = self.client.get(
                "https://stock.xueqiu.com/v5/stock/hot_stock/list.json",
                params={"size": limit, "type": market_type, "_type": "10"},
            )
            resp.raise_for_status()
            data = resp.json()

            results = []
            for item in data.get("data", {}).get("items", []):
                results.append(SocialHotStock(
                    symbol=item.get("code", ""),
                    name=item.get("name", ""),
                    mention_count=item.get("follow_count", 0),
                    keywords=[],
                ))
            return results
        except Exception:
            return []

    def fetch_posts_by_symbol(self, symbol: str, limit: int = 100) -> list[SocialPost]:
        """获取某只股票的雪球帖子"""
        xq_symbol = self._to_xueqiu_symbol(symbol)
        try:
            resp = self.client.get(
                f"https://xueqiu.com/statuses/stock_timeline.json",
                params={"symbol_id": xq_symbol, "count": min(limit, 50), "source": "all"},
            )
            resp.raise_for_status()
            data = resp.json()

            posts = []
            for item in data.get("list", []):
                posts.append(SocialPost(
                    id=f"xq:{item.get('id', '')}",
                    content=item.get("text", "")[:300],
                    author=item.get("user", {}).get("screen_name", ""),
                    source_name=self.name,
                    market=self._detect_market(symbol),
                    published_at=datetime.fromtimestamp(item.get("created_at", 0) / 1000),
                    likes=item.get("like_count", 0),
                    comments=item.get("reply_count", 0),
                    related_symbols=[symbol],
                ))
            return posts
        except Exception:
            return []

    def fetch_trending_topics(self, market: str, limit: int = 10) -> list[TrendingTopic]:
        """获取雪球热门话题"""
        try:
            resp = self.client.get(
                "https://xueqiu.com/statuses/hot/listV2.json",
                params={"since_id": -1, "size": limit * 3},
            )
            resp.raise_for_status()
            data = resp.json()

            # Extract topics from hot posts
            topic_counts: dict[str, int] = {}
            for item in data.get("items", []):
                text = item.get("original_status", {}).get("description", "")
                # Simple topic extraction
                if "#" in text:
                    for part in text.split("#"):
                        topic = part.strip()[:20]
                        if topic and len(topic) > 2:
                            topic_counts[topic] = topic_counts.get(topic, 0) + 1

            topics = []
            for topic, count in sorted(topic_counts.items(), key=lambda x: x[1], reverse=True)[:limit]:
                topics.append(TrendingTopic(
                    topic=topic,
                    mention_count=count,
                    related_symbols=[],
                ))
            return topics
        except Exception:
            return []

    def _to_xueqiu_symbol(self, symbol: str) -> str:
        symbol = symbol.upper()
        if symbol.startswith("SH") or symbol.startswith("SZ"):
            return symbol
        if symbol.isdigit() and len(symbol) == 6:
            return f"SH{symbol}" if symbol[0] in "69" else f"SZ{symbol}"
        return symbol

    def _detect_market(self, symbol: str) -> str:
        symbol = symbol.upper()
        if symbol.startswith("SH") or symbol.startswith("SZ") or (symbol.isdigit() and len(symbol) == 6):
            return "cn"
        if symbol.isdigit() and len(symbol) == 5:
            return "hk"
        return "us"
