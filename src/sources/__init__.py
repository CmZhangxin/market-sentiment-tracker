"""Data source registry and abstract base"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional

from rich.console import Console
from rich.table import Table

from ..models import Article, SocialPost, SocialHotStock, TrendingTopic


class BaseNewsSource(ABC):
    """新闻数据源抽象基类"""

    name: str = "unknown"
    markets: list[str] = []  # ["cn", "hk", "us"]

    @abstractmethod
    def fetch_latest(self, market: str, limit: int = 20) -> list[Article]:
        ...

    @abstractmethod
    def fetch_by_symbol(self, symbol: str, limit: int = 15) -> list[Article]:
        ...

    @abstractmethod
    def search(self, query: str, limit: int = 20) -> list[Article]:
        ...

    def fetch_detail(self, article_id: str) -> Optional[Article]:
        return None


class BaseSocialSource(ABC):
    """社交媒体数据源抽象基类"""

    name: str = "unknown"
    markets: list[str] = []

    @abstractmethod
    def fetch_hot_stocks(self, market: str, limit: int = 20) -> list[SocialHotStock]:
        ...

    @abstractmethod
    def fetch_posts_by_symbol(self, symbol: str, limit: int = 100) -> list[SocialPost]:
        ...

    @abstractmethod
    def fetch_trending_topics(self, market: str, limit: int = 10) -> list[TrendingTopic]:
        ...


class SourceRegistry:
    """数据源注册中心"""

    def __init__(self):
        self._news_sources: list[BaseNewsSource] = []
        self._social_sources: list[BaseSocialSource] = []
        self._errors: dict[str, list[str]] = {}
        self._initialized = False

    def _ensure_init(self):
        if not self._initialized:
            self._initialize_sources()
            self._initialized = True

    def _initialize_sources(self):
        """延迟初始化所有数据源"""
        from .cls_source import ClsNewsSource
        from .eastmoney_source import EastmoneyNewsSource, EastmoneySocialSource
        from .xueqiu_source import XueqiuNewsSource, XueqiuSocialSource
        from .weibo_source import WeiboSocialSource
        from .futu_source import FutuSocialSource
        from .tonghuashun_source import TonghuashunSocialSource
        from .new_media_source import DouyinFinanceSocialSource, XiaohongshuFinanceSocialSource

        # 新闻源（全部国内）
        self._news_sources = [
            ClsNewsSource(),         # 财联社 - A股快讯
            EastmoneyNewsSource(),   # 东方财富 - A股/港股新闻
            XueqiuNewsSource(),      # 雪球 - A股/港股/美股观点
        ]

        # 社交平台（全部国内，无需海外账号）
        self._social_sources = [
            EastmoneySocialSource(),           # 东方财富股吧 - A股散户第一社区
            XueqiuSocialSource(),              # 雪球 - 价值投资者聚集
            WeiboSocialSource(),               # 微博财经 - 舆论风向标
            TonghuashunSocialSource(),         # 同花顺 - 热股+概念板块
            FutuSocialSource(),                # 富途牛牛 - 港美股社区
            DouyinFinanceSocialSource(),       # 抖音财经 - 新生代散户
            XiaohongshuFinanceSocialSource(),  # 小红书理财 - 基民情绪
        ]

    def get_sources_for_market(self, market: str, source_type: str = "news") -> list:
        """获取指定市场的数据源"""
        self._ensure_init()
        if source_type == "news":
            return [s for s in self._news_sources if market in s.markets]
        else:
            return [s for s in self._social_sources if market in s.markets]

    def get_all_news_sources(self) -> list[BaseNewsSource]:
        self._ensure_init()
        return self._news_sources

    def get_source(self, name: str) -> Optional[BaseNewsSource]:
        self._ensure_init()
        for s in self._news_sources:
            if s.name == name:
                return s
        return None

    def get_sector_source(self, market: str):
        """获取板块数据源"""
        self._ensure_init()
        # Return the first source that supports sector data
        for s in self._news_sources:
            if market in s.markets and hasattr(s, "fetch_sectors"):
                return s
        return None

    def resolve_symbol_name(self, symbol: str) -> Optional[str]:
        """解析股票代码为名称"""
        self._ensure_init()
        for source in self._news_sources:
            if hasattr(source, "resolve_name"):
                name = source.resolve_name(symbol)
                if name:
                    return name
        return None

    def report_error(self, source_name: str, error: str):
        if source_name not in self._errors:
            self._errors[source_name] = []
        self._errors[source_name].append(error)

    def print_status(self, console: Console):
        """打印所有数据源状态"""
        self._ensure_init()
        table = Table(title="[bold]数据源状态[/bold]")
        table.add_column("名称", width=16)
        table.add_column("类型", width=8)
        table.add_column("市场", width=12)
        table.add_column("状态", width=8)
        table.add_column("错误", width=30)

        for s in self._news_sources:
            errors = self._errors.get(s.name, [])
            status = "[red]异常[/red]" if errors else "[green]正常[/green]"
            table.add_row(
                s.name, "新闻", ", ".join(s.markets), status,
                errors[-1][:28] if errors else "-",
            )

        for s in self._social_sources:
            errors = self._errors.get(s.name, [])
            status = "[red]异常[/red]" if errors else "[green]正常[/green]"
            table.add_row(
                s.name, "社交", ", ".join(s.markets), status,
                errors[-1][:28] if errors else "-",
            )

        console.print(table)


# Global registry singleton
registry = SourceRegistry()
