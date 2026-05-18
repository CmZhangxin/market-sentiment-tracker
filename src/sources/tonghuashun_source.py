"""同花顺数据源 - A股散户社区 + 热股追踪"""

from __future__ import annotations

from datetime import datetime

import httpx

from . import BaseSocialSource
from ..models import SocialPost, SocialHotStock, TrendingTopic


class TonghuashunSocialSource(BaseSocialSource):
    """同花顺社交数据源

    覆盖市场: A股
    特点: A股散户第二大社区（仅次于东方财富），
          问财AI搜索、热股追踪、概念板块讨论
    """

    name = "同花顺"
    markets = ["cn"]

    def __init__(self):
        self.client = httpx.Client(
            headers={
                "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X)",
                "Referer": "https://t.10jqka.com.cn/",
            },
            timeout=10.0,
        )

    def fetch_hot_stocks(self, market: str, limit: int = 20) -> list[SocialHotStock]:
        """获取同花顺热股榜"""
        try:
            resp = self.client.get(
                "https://dq.10jqka.com.cn/fuyao/hot_list_data/out/hot_list/v1/stock",
                params={"type": "day", "market": "A", "count": limit},
            )
            resp.raise_for_status()
            data = resp.json()

            results = []
            for item in data.get("data", {}).get("stock_list", []):
                results.append(SocialHotStock(
                    symbol=item.get("code", ""),
                    name=item.get("name", ""),
                    mention_count=item.get("hot_value", 0),
                    keywords=item.get("tag", "").split(",")[:3] if item.get("tag") else [],
                    heat=min(5, int(item.get("order", 20)) // 4 + 1) if item.get("order") else 1,
                ))
            return results
        except Exception:
            return []

    def fetch_posts_by_symbol(self, symbol: str, limit: int = 100) -> list[SocialPost]:
        """获取同花顺个股社区帖子"""
        try:
            resp = self.client.get(
                f"https://t.10jqka.com.cn/circle/stock/{symbol}",
                params={"page": 1, "size": min(limit, 30)},
            )
            resp.raise_for_status()
            data = resp.json()

            posts = []
            for item in data.get("data", {}).get("list", []):
                posts.append(SocialPost(
                    id=f"ths:{item.get('id', '')}",
                    content=item.get("content", "")[:300],
                    author=item.get("user", {}).get("nickname", ""),
                    source_name=self.name,
                    market="cn",
                    published_at=self._parse_time(item.get("ctime", "")),
                    likes=item.get("like_num", 0),
                    comments=item.get("comment_num", 0),
                    related_symbols=[symbol],
                ))
            return posts
        except Exception:
            return []

    def fetch_trending_topics(self, market: str, limit: int = 10) -> list[TrendingTopic]:
        """获取同花顺热门概念/板块"""
        try:
            resp = self.client.get(
                "https://dq.10jqka.com.cn/fuyao/hot_list_data/out/hot_list/v1/plate",
                params={"type": "day", "market": "A", "count": limit},
            )
            resp.raise_for_status()
            data = resp.json()

            topics = []
            for item in data.get("data", {}).get("plate_list", []):
                topics.append(TrendingTopic(
                    topic=item.get("name", ""),
                    mention_count=item.get("hot_value", 0),
                    related_symbols=item.get("stocks", [])[:5],
                ))
            return topics
        except Exception:
            return []

    def _parse_time(self, time_str: str) -> datetime:
        try:
            return datetime.fromtimestamp(int(time_str))
        except (ValueError, TypeError):
            return datetime.now()
