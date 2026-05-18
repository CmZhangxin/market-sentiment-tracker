"""富途牛牛/moomoo 数据源 - 港股+美股社区"""

from __future__ import annotations

import os
from datetime import datetime

import httpx

from . import BaseSocialSource
from ..models import SocialPost, SocialHotStock, TrendingTopic


class FutuSocialSource(BaseSocialSource):
    """富途牛牛/moomoo 社交数据源

    覆盖市场: 港股、美股
    特点: 港美股投资者核心社区，机构/散户共存，讨论质量较高
    """

    name = "富途牛牛"
    markets = ["hk", "us"]

    def __init__(self):
        self.token = os.getenv("SENTIMENT_FUTU_TOKEN", "")
        self.client = httpx.Client(
            headers={
                "User-Agent": "Mozilla/5.0",
                "Futu-Token": self.token,
            },
            timeout=10.0,
        )

    def fetch_hot_stocks(self, market: str, limit: int = 20) -> list[SocialHotStock]:
        """获取富途社区热议股票"""
        try:
            market_code = {"hk": "HK", "us": "US"}.get(market, "HK")
            resp = self.client.get(
                "https://www.futunn.com/quote-api/hot-stock",
                params={"market": market_code, "limit": limit},
            )
            resp.raise_for_status()
            data = resp.json()

            results = []
            for item in data.get("data", {}).get("list", []):
                results.append(SocialHotStock(
                    symbol=item.get("code", ""),
                    name=item.get("name", ""),
                    mention_count=item.get("discussion_count", 0),
                    keywords=item.get("hot_tags", [])[:3],
                ))
            return results
        except Exception:
            return []

    def fetch_posts_by_symbol(self, symbol: str, limit: int = 100) -> list[SocialPost]:
        """获取某只股票的富途社区帖子"""
        try:
            resp = self.client.get(
                "https://www.futunn.com/community-api/post/list",
                params={"stock_code": symbol, "page_size": min(limit, 30)},
            )
            resp.raise_for_status()
            data = resp.json()

            posts = []
            for item in data.get("data", {}).get("list", []):
                posts.append(SocialPost(
                    id=f"futu:{item.get('id', '')}",
                    content=item.get("content", "")[:300],
                    author=item.get("user_name", ""),
                    source_name=self.name,
                    market="hk" if len(symbol) == 5 and symbol.isdigit() else "us",
                    published_at=self._parse_time(item.get("create_time", "")),
                    likes=item.get("like_count", 0),
                    comments=item.get("comment_count", 0),
                    related_symbols=[symbol],
                ))
            return posts
        except Exception:
            return []

    def fetch_trending_topics(self, market: str, limit: int = 10) -> list[TrendingTopic]:
        """获取富途热门话题"""
        try:
            resp = self.client.get(
                "https://www.futunn.com/community-api/topic/hot",
                params={"market": market.upper(), "limit": limit},
            )
            resp.raise_for_status()
            data = resp.json()

            topics = []
            for item in data.get("data", {}).get("list", []):
                topics.append(TrendingTopic(
                    topic=item.get("title", ""),
                    mention_count=item.get("discussion_count", 0),
                    related_symbols=item.get("related_stocks", [])[:3],
                ))
            return topics
        except Exception:
            return []

    def _parse_time(self, time_str: str) -> datetime:
        try:
            return datetime.fromisoformat(time_str)
        except (ValueError, TypeError, AttributeError):
            return datetime.now()
