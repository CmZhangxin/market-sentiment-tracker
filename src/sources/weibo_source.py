"""微博财经数据源 - A股散户+KOL+官媒舆情"""

from __future__ import annotations

import os
from datetime import datetime

import httpx

from . import BaseSocialSource
from ..models import SocialPost, SocialHotStock, TrendingTopic


class WeiboSocialSource(BaseSocialSource):
    """微博财经社交数据源

    覆盖市场: A股、港股
    特点: 中国散户舆情主阵地，财经大V/官媒/券商研究所出没
    数据: 超话热帖、财经热搜、个股讨论
    """

    name = "微博财经"
    markets = ["cn", "hk"]

    def __init__(self):
        self.client = httpx.Client(
            headers={
                "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X)",
                "Referer": "https://m.weibo.cn/",
            },
            timeout=10.0,
        )

    def fetch_hot_stocks(self, market: str, limit: int = 20) -> list[SocialHotStock]:
        """获取微博财经热议股票"""
        results: list[SocialHotStock] = []

        try:
            # 微博财经热搜榜
            resp = self.client.get(
                "https://m.weibo.cn/api/container/getIndex",
                params={"containerid": "106003type=25&t=3&disable_hot=1&filter_type=realtimehot"},
            )
            resp.raise_for_status()
            data = resp.json()

            for item in data.get("data", {}).get("cards", []):
                for card_group in item.get("card_group", []):
                    desc = card_group.get("desc", "")
                    # 从热搜中提取股票相关内容
                    if any(kw in desc for kw in ["股", "A股", "港股", "涨", "跌", "基金", "板块"]):
                        results.append(SocialHotStock(
                            symbol="",
                            name=desc[:20],
                            mention_count=card_group.get("desc_extr", 0) or 0,
                            keywords=[desc[:30]],
                        ))
        except Exception:
            pass

        # 补充：财经超话热帖
        try:
            resp = self.client.get(
                "https://m.weibo.cn/api/container/getIndex",
                params={"containerid": "10080848ed0f7f62e4a0a1c4daa2e842d0c2ee"},  # 财经超话
            )
            resp.raise_for_status()
            data = resp.json()

            for card in data.get("data", {}).get("cards", []):
                mblog = card.get("mblog", {})
                if mblog:
                    text = mblog.get("text", "")[:100]
                    results.append(SocialHotStock(
                        symbol="",
                        name=text[:20],
                        mention_count=mblog.get("reposts_count", 0) + mblog.get("comments_count", 0),
                        keywords=self._extract_keywords(text),
                    ))
        except Exception:
            pass

        results.sort(key=lambda x: x.mention_count, reverse=True)
        return results[:limit]

    def fetch_posts_by_symbol(self, symbol: str, limit: int = 100) -> list[SocialPost]:
        """搜索特定股票的微博帖子"""
        posts: list[SocialPost] = []

        try:
            resp = self.client.get(
                "https://m.weibo.cn/api/container/getIndex",
                params={
                    "containerid": f"100103type=1&q={symbol}",
                    "page_type": "searchall",
                },
            )
            resp.raise_for_status()
            data = resp.json()

            for card in data.get("data", {}).get("cards", []):
                mblog = card.get("mblog", {})
                if mblog:
                    posts.append(SocialPost(
                        id=f"wb:{mblog.get('id', '')}",
                        content=self._clean_html(mblog.get("text", ""))[:300],
                        author=mblog.get("user", {}).get("screen_name", ""),
                        source_name=self.name,
                        market="cn",
                        published_at=self._parse_time(mblog.get("created_at", "")),
                        likes=mblog.get("attitudes_count", 0),
                        comments=mblog.get("comments_count", 0),
                        related_symbols=[symbol],
                    ))
        except Exception:
            pass

        return posts[:limit]

    def fetch_trending_topics(self, market: str, limit: int = 10) -> list[TrendingTopic]:
        """获取微博财经热门话题"""
        topics: list[TrendingTopic] = []

        try:
            resp = self.client.get(
                "https://m.weibo.cn/api/container/getIndex",
                params={"containerid": "106003type=25&t=3&disable_hot=1&filter_type=realtimehot"},
            )
            resp.raise_for_status()
            data = resp.json()

            for item in data.get("data", {}).get("cards", []):
                for card_group in item.get("card_group", []):
                    desc = card_group.get("desc", "")
                    if any(kw in desc for kw in ["股", "基金", "投资", "涨", "跌", "A股",
                                                  "港股", "美股", "板块", "概念", "牛市", "熊市"]):
                        topics.append(TrendingTopic(
                            topic=desc,
                            mention_count=card_group.get("desc_extr", 0) or 0,
                            related_symbols=[],
                        ))
        except Exception:
            pass

        topics.sort(key=lambda x: x.mention_count, reverse=True)
        return topics[:limit]

    def _extract_keywords(self, text: str) -> list[str]:
        """提取关键词"""
        import re
        # 提取 # 话题标签
        tags = re.findall(r'#([^#]+)#', text)
        return tags[:3] if tags else [text[:10]]

    def _clean_html(self, html: str) -> str:
        """清除 HTML 标签"""
        import re
        return re.sub(r'<[^>]+>', '', html)

    def _parse_time(self, time_str: str) -> datetime:
        """解析微博时间格式"""
        try:
            # 微博返回多种格式: "刚刚", "X分钟前", "今天 HH:MM", "MM-DD"
            if "刚刚" in time_str:
                return datetime.now()
            if "分钟前" in time_str:
                import re
                mins = int(re.search(r'(\d+)', time_str).group(1))
                from datetime import timedelta
                return datetime.now() - timedelta(minutes=mins)
            if "小时前" in time_str:
                import re
                hours = int(re.search(r'(\d+)', time_str).group(1))
                from datetime import timedelta
                return datetime.now() - timedelta(hours=hours)
            return datetime.now()
        except Exception:
            return datetime.now()
