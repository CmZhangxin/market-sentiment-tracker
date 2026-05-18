"""东方财富数据源 - 新闻 + 股吧社交"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

import httpx

from . import BaseNewsSource, BaseSocialSource
from ..models import Article, SocialPost, SocialHotStock, TrendingTopic


class EastmoneyNewsSource(BaseNewsSource):
    """东方财富新闻数据源

    覆盖市场: A股、港股
    数据类型: 要闻、个股新闻、研报摘要
    """

    name = "东方财富"
    markets = ["cn", "hk"]

    def __init__(self):
        self.client = httpx.Client(
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=10.0,
        )

    def fetch_latest(self, market: str, limit: int = 20) -> list[Article]:
        """获取最新快讯/要闻"""
        try:
            # 东方财富快讯 - JSONP 接口（已验证可用）
            resp = self.client.get(
                f"https://newsapi.eastmoney.com/kuaixun/v1/getlist_101_ajaxResult_{limit}_1_.html",
            )
            resp.raise_for_status()
            text = resp.text

            # 解析 JSONP: var ajaxResult={...}
            import json
            json_str = text.replace("var ajaxResult=", "").strip().rstrip(";")
            data = json.loads(json_str)

            articles = []
            for item in data.get("LivesList", [])[:limit]:
                articles.append(Article(
                    id=f"em:{item.get('newsid', item.get('id', ''))}",
                    title=item.get("title", ""),
                    source_name=self.name,
                    market=market,
                    published_at=self._parse_time(item.get("showtime", "")),
                    summary=item.get("digest", item.get("title", "")),
                    url=item.get("url_w") or item.get("url_m"),
                ))
            return articles
        except Exception as e:
            raise RuntimeError(f"EastmoneyNewsSource error: {e}")

    def fetch_by_symbol(self, symbol: str, limit: int = 15) -> list[Article]:
        """按个股获取新闻"""
        try:
            code = self._normalize_code(symbol)
            resp = self.client.get(
                "https://np-listapi.eastmoney.com/comm/web/getNewsByStock",
                params={"code": code, "pageSize": limit, "pageIndex": 1},
            )
            resp.raise_for_status()
            data = resp.json()

            articles = []
            for item in data.get("data", {}).get("list", []):
                articles.append(Article(
                    id=f"em:{item.get('art_code', '')}",
                    title=item.get("art_title", ""),
                    source_name=self.name,
                    market="cn",
                    published_at=self._parse_time(item.get("art_showTime", "")),
                    summary=item.get("art_digest"),
                    related_symbols=[symbol],
                ))
            return articles
        except Exception as e:
            raise RuntimeError(f"EastmoneyNewsSource by_symbol error: {e}")

    def search(self, query: str, limit: int = 20) -> list[Article]:
        """搜索新闻"""
        try:
            resp = self.client.get(
                "https://search-api-web.eastmoney.com/search/jsonp",
                params={"type": "news", "keyword": query, "pageIndex": 1, "pageSize": limit},
            )
            # Parse JSONP response
            articles = []
            # Simplified - in production parse the actual JSONP
            return articles
        except Exception:
            return []

    def _parse_time(self, time_str: str) -> datetime:
        try:
            return datetime.strptime(time_str, "%Y-%m-%d %H:%M:%S")
        except (ValueError, TypeError):
            return datetime.now()

    def _normalize_code(self, symbol: str) -> str:
        """标准化为东方财富股票代码格式"""
        symbol = symbol.upper().replace("SH", "").replace("SZ", "")
        if symbol.startswith("6") or symbol.startswith("9"):
            return f"SH{symbol}"
        elif symbol.startswith("0") or symbol.startswith("3"):
            return f"SZ{symbol}"
        return symbol


class EastmoneySocialSource(BaseSocialSource):
    """东方财富人气榜 + 股吧社交数据源"""

    name = "东财股吧"
    markets = ["cn", "hk"]

    def __init__(self):
        self.client = httpx.Client(
            headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"},
            timeout=10.0,
        )

    def fetch_hot_stocks(self, market: str, limit: int = 20) -> list[SocialHotStock]:
        """获取东方财富人气榜（已验证可用）"""
        try:
            # Step 1: 获取人气排名
            resp = self.client.post(
                "https://emappdata.eastmoney.com/stockrank/getAllCurrentList",
                json={
                    "appId": "appId01",
                    "globalId": "786e4c21-70dc-435a-93bb-38",
                    "pageNo": 1,
                    "pageSize": limit,
                },
                headers={"Content-Type": "application/json"},
            )
            resp.raise_for_status()
            data = resp.json()
            rank_list = data.get("data", [])
            if not rank_list:
                return []

            # Step 2: 批量获取股票名称和行情
            codes = [it["sc"] for it in rank_list]
            secids = ",".join([
                f'{"1" if c.startswith("SH") else "0"}.{c[2:]}'
                for c in codes
            ])
            resp2 = self.client.get(
                "https://push2.eastmoney.com/api/qt/ulist.np/get",
                params={"fltt": 2, "fields": "f12,f14,f2,f3,f8", "secids": secids},
            )
            resp2.raise_for_status()
            names_data = resp2.json()
            diffs = names_data.get("data", {}).get("diff", [])

            # 构建 code->info 映射
            info_map = {d.get("f12", ""): d for d in diffs}

            results = []
            for i, item in enumerate(rank_list):
                code_raw = item["sc"][2:]  # 去掉 SH/SZ 前缀
                info = info_map.get(code_raw, {})
                results.append(SocialHotStock(
                    symbol=item["sc"],
                    name=info.get("f14", code_raw),
                    mention_count=limit - i,  # 用排名作为热度权重
                    keywords=[f"涨幅{info.get('f3', 0)}%", f"换手{info.get('f8', 0)}%"],
                    heat=min(5, (limit - i) // (limit // 5 + 1) + 1),
                ))
            return results
        except Exception:
            return []

    def fetch_posts_by_symbol(self, symbol: str, limit: int = 100) -> list[SocialPost]:
        """获取某只股票的股吧帖子"""
        try:
            code = symbol.replace("SH", "").replace("SZ", "")
            resp = self.client.get(
                f"https://guba.eastmoney.com/interface/GetData",
                params={"code": code, "type": "new", "count": limit},
            )
            resp.raise_for_status()
            data = resp.json()

            posts = []
            for item in data.get("data", {}).get("list", []):
                posts.append(SocialPost(
                    id=f"guba:{item.get('post_id', '')}",
                    content=item.get("post_title", "") + " " + item.get("post_content", "")[:200],
                    author=item.get("nick_name", ""),
                    source_name=self.name,
                    market="cn",
                    published_at=self._parse_time(item.get("post_publish_time", "")),
                    likes=item.get("post_click_count", 0),
                    comments=item.get("reply_count", 0),
                    related_symbols=[symbol],
                ))
            return posts
        except Exception:
            return []

    def fetch_trending_topics(self, market: str, limit: int = 10) -> list[TrendingTopic]:
        """获取热门话题（基于人气榜推导）"""
        hot = self.fetch_hot_stocks(market=market, limit=limit)
        return [
            TrendingTopic(
                topic=f"{s.name}({s.symbol})",
                mention_count=s.mention_count,
                related_symbols=[s.symbol],
            )
            for s in hot
        ]

    def _parse_time(self, time_str: str) -> datetime:
        try:
            return datetime.strptime(time_str, "%Y-%m-%d %H:%M:%S")
        except (ValueError, TypeError):
            return datetime.now()
