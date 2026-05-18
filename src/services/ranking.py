"""Ranking service"""

from __future__ import annotations

from dataclasses import dataclass, field
from rich.table import Table


@dataclass
class RankResult:
    """排名结果"""
    market: str
    sort_by: str
    items: list = field(default_factory=list)

    def to_rich_table(self) -> Table:
        sort_labels = {"bullish": "最看涨", "bearish": "最看跌", "change": "情绪异动"}
        table = Table(title=f"[bold]{self.market.upper()} 情绪排名 ({sort_labels.get(self.sort_by, '')})[/bold]")
        table.add_column("#", width=4)
        table.add_column("股票", width=18)
        table.add_column("情绪评分", width=10)
        table.add_column("讨论量", width=10)

        for i, item in enumerate(self.items, 1):
            color = "green" if item.get("score", 0) >= 20 else ("red" if item.get("score", 0) <= -20 else "yellow")
            table.add_row(
                str(i),
                f"{item.get('name', '')} ({item.get('symbol', '')})",
                f"[{color}]{item.get('score', 0):+d}[/{color}]",
                f"{item.get('mentions', 0):,}",
            )
        return table


def get_sentiment_rank(market: str, top: int = 20, sort_by: str = "bullish") -> RankResult:
    """按情绪对股票排名"""
    from .social_service import SocialService
    from ..analyzer import SentimentAnalyzer

    svc = SocialService()
    analyzer = SentimentAnalyzer()

    hot_stocks = svc.get_hot_stocks(market=market, limit=top * 2)

    items = []
    for stock in hot_stocks:
        items.append({
            "symbol": stock.symbol,
            "name": stock.name,
            "score": stock.sentiment_score,
            "mentions": stock.mention_count,
        })

    # Sort
    if sort_by == "bullish":
        items.sort(key=lambda x: x["score"], reverse=True)
    elif sort_by == "bearish":
        items.sort(key=lambda x: x["score"])
    else:  # change - by absolute value
        items.sort(key=lambda x: abs(x["score"]), reverse=True)

    return RankResult(market=market, sort_by=sort_by, items=items[:top])
