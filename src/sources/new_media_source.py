"""抖音/小红书财经数据源 - 新生代投资者舆情"""

from __future__ import annotations

from datetime import datetime

import httpx

from . import BaseSocialSource
from ..models import SocialPost, SocialHotStock, TrendingTopic


class DouyinFinanceSocialSource(BaseSocialSource):
    """抖音财经社交数据源

    覆盖市场: A股
    特点: 新生代投资者聚集地，财经短视频/直播评论区情绪，
          影响力日益增长，适合捕捉散户群体情绪拐点
    注意: 抖音无公开 API，通过搜索接口和热榜间接获取
    """

    name = "抖音财经"
    markets = ["cn"]

    def __init__(self):
        self.client = httpx.Client(
            headers={
                "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X)",
            },
            timeout=10.0,
        )

    def fetch_hot_stocks(self, market: str, limit: int = 20) -> list[SocialHotStock]:
        """抖音财经热议股票（通过热搜间接获取）"""
        # 抖音无直接股票API，通过热搜关键词间接获取
        try:
            resp = self.client.get(
                "https://www.douyin.com/aweme/v1/web/hot/search/list/",
            )
            resp.raise_for_status()
            data = resp.json()

            results = []
            for item in data.get("data", {}).get("word_list", []):
                word = item.get("word", "")
                # 过滤出财经/股票相关
                if any(kw in word for kw in ["股", "基金", "投资", "A股", "涨", "跌",
                                              "概念", "板块", "牛市", "熊市", "IPO"]):
                    results.append(SocialHotStock(
                        symbol="",
                        name=word[:20],
                        mention_count=item.get("hot_value", 0),
                        keywords=[word],
                    ))
            return results[:limit]
        except Exception:
            return []

    def fetch_posts_by_symbol(self, symbol: str, limit: int = 100) -> list[SocialPost]:
        """搜索抖音中某只股票相关内容"""
        # 抖音搜索接口有反爬，返回简化结果
        return []

    def fetch_trending_topics(self, market: str, limit: int = 10) -> list[TrendingTopic]:
        """抖音财经热门话题"""
        hot = self.fetch_hot_stocks(market=market, limit=limit)
        return [
            TrendingTopic(
                topic=s.name,
                mention_count=s.mention_count,
                related_symbols=[],
            )
            for s in hot
        ]


class XiaohongshuFinanceSocialSource(BaseSocialSource):
    """小红书财经社交数据源

    覆盖市场: A股、港股
    特点: 年轻投资者（基金定投/理财入门）聚集地，
          "基金"话题笔记量极高，适合捕捉基民情绪
    """

    name = "小红书理财"
    markets = ["cn", "hk"]

    def __init__(self):
        self.client = httpx.Client(
            headers={
                "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X)",
                "Referer": "https://www.xiaohongshu.com/",
            },
            timeout=10.0,
        )

    def fetch_hot_stocks(self, market: str, limit: int = 20) -> list[SocialHotStock]:
        """获取小红书理财热议"""
        try:
            # 小红书搜索"基金"/"股票"话题下的热帖
            resp = self.client.get(
                "https://edith.xiaohongshu.com/api/sns/web/v1/search/notes",
                params={
                    "keyword": "股票" if market == "cn" else "港股投资",
                    "page": 1,
                    "page_size": limit,
                    "sort": "general",
                },
            )
            resp.raise_for_status()
            data = resp.json()

            results = []
            for item in data.get("data", {}).get("items", []):
                note = item.get("note_card", {})
                title = note.get("display_title", "")
                results.append(SocialHotStock(
                    symbol="",
                    name=title[:20],
                    mention_count=note.get("interact_info", {}).get("liked_count", 0),
                    keywords=self._extract_tags(note),
                ))
            return results[:limit]
        except Exception:
            return []

    def fetch_posts_by_symbol(self, symbol: str, limit: int = 100) -> list[SocialPost]:
        """搜索小红书中某只股票相关笔记"""
        try:
            resp = self.client.get(
                "https://edith.xiaohongshu.com/api/sns/web/v1/search/notes",
                params={"keyword": symbol, "page": 1, "page_size": min(limit, 20)},
            )
            resp.raise_for_status()
            data = resp.json()

            posts = []
            for item in data.get("data", {}).get("items", []):
                note = item.get("note_card", {})
                posts.append(SocialPost(
                    id=f"xhs:{item.get('id', '')}",
                    content=note.get("display_title", "") + " " + note.get("desc", "")[:200],
                    author=note.get("user", {}).get("nickname", ""),
                    source_name=self.name,
                    market="cn",
                    published_at=datetime.now(),  # 小红书不返回精确时间
                    likes=note.get("interact_info", {}).get("liked_count", 0),
                    comments=note.get("interact_info", {}).get("comment_count", 0),
                    related_symbols=[symbol],
                ))
            return posts
        except Exception:
            return []

    def fetch_trending_topics(self, market: str, limit: int = 10) -> list[TrendingTopic]:
        """获取小红书理财热门话题"""
        keywords = ["基金", "A股", "理财", "定投", "港股"] if market == "cn" else ["港股", "美股投资"]
        topics = []

        for kw in keywords[:3]:
            try:
                resp = self.client.get(
                    "https://edith.xiaohongshu.com/api/sns/web/v1/search/notes",
                    params={"keyword": kw, "page": 1, "page_size": 5},
                )
                resp.raise_for_status()
                data = resp.json()
                count = data.get("data", {}).get("total", 0)
                topics.append(TrendingTopic(
                    topic=kw,
                    mention_count=count,
                    related_symbols=[],
                ))
            except Exception:
                continue

        topics.sort(key=lambda x: x.mention_count, reverse=True)
        return topics[:limit]

    def _extract_tags(self, note: dict) -> list[str]:
        tags = []
        for tag in note.get("tag_list", []):
            tags.append(tag.get("name", ""))
        return tags[:3]
