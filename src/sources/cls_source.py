"""财联社数据源 - A股快讯/新闻"""

from __future__ import annotations

import os
from datetime import datetime
from typing import Optional

import httpx

from . import BaseNewsSource
from ..models import Article


class ClsNewsSource(BaseNewsSource):
    """财联社 (cls.cn) 新闻数据源

    覆盖市场: A股
    数据类型: 快讯、深度新闻、公告
    """

    name = "财联社"
    markets = ["cn"]

    BASE_URL = "https://www.cls.cn"

    def __init__(self):
        self.client = httpx.Client(
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
                "Referer": "https://www.cls.cn/",
            },
            timeout=10.0,
        )

    def fetch_latest(self, market: str, limit: int = 20) -> list[Article]:
        """拉取最新电报快讯"""
        try:
            resp = self.client.get(
                f"{self.BASE_URL}/nodeapi/updateTelegraphList",
                params={
                    "app": "CailianpressWeb",
                    "os": "web",
                    "rn": limit,
                },
            )
            resp.raise_for_status()
            data = resp.json()

            articles = []
            for item in data.get("data", {}).get("roll_data", []):
                title = item.get("title") or ""
                brief = item.get("brief") or item.get("content") or ""
                if not title and brief:
                    # 电报快讯通常 title 在 brief 中的【】里
                    if "【" in brief and "】" in brief:
                        title = brief[brief.index("【")+1:brief.index("】")]
                    else:
                        title = brief[:80]
                articles.append(Article(
                    id=f"cls:{item.get('id', '')}",
                    title=title,
                    source_name=self.name,
                    market="cn",
                    published_at=datetime.fromtimestamp(item.get("ctime", 0)),
                    summary=brief[:200] if brief else None,
                    content=item.get("content"),
                    related_symbols=self._extract_symbols(item),
                ))
            return articles
        except Exception as e:
            raise RuntimeError(f"ClsNewsSource fetch_latest error: {e}")

    def fetch_by_symbol(self, symbol: str, limit: int = 15) -> list[Article]:
        """按股票代码搜索新闻"""
        return self.search(query=symbol, limit=limit)

    def search(self, query: str, limit: int = 20) -> list[Article]:
        """关键词搜索"""
        try:
            resp = self.client.get(
                f"{self.BASE_URL}/search",
                params={
                    "app": "CailianpressWeb",
                    "os": "web",
                    "keyword": query,
                    "page": 1,
                    "rn": limit,
                    "type": "article",
                },
            )
            resp.raise_for_status()
            data = resp.json()

            articles = []
            for item in data.get("data", {}).get("article", {}).get("data", []):
                articles.append(Article(
                    id=f"cls:{item.get('id', '')}",
                    title=item.get("title", ""),
                    source_name=self.name,
                    market="cn",
                    published_at=datetime.fromtimestamp(item.get("ctime", 0)),
                    summary=item.get("brief"),
                    url=f"https://www.cls.cn/detail/{item.get('id')}",
                ))
            return articles
        except Exception as e:
            raise RuntimeError(f"ClsNewsSource search error: {e}")

    def _extract_symbols(self, item: dict) -> list[str]:
        """从新闻中提取关联股票代码"""
        symbols = []
        for stock in item.get("stocks", []):
            if "code" in stock:
                symbols.append(stock["code"])
        return symbols
