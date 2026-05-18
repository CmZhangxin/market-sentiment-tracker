"""Alert service - sentiment anomaly detection"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from rich.panel import Panel


@dataclass
class SentimentAlert:
    """情绪异动预警"""
    symbol: str
    name: str
    current_score: int
    previous_score: int
    change: int
    trigger_reason: str
    timestamp: datetime

    def to_rich_panel(self) -> Panel:
        direction = "📈" if self.change > 0 else "📉"
        color = "green" if self.change > 0 else "red"
        return Panel(
            f"{direction} [{color}]{self.change:+d}[/{color}]  "
            f"({self.previous_score:+d} → {self.current_score:+d})\n"
            f"原因: {self.trigger_reason}\n"
            f"[dim]{self.timestamp.strftime('%H:%M')}[/dim]",
            title=f"[bold]{self.name} ({self.symbol})[/bold]",
            border_style=color,
        )


def get_sentiment_alerts(market: str, threshold: int = 30) -> list[SentimentAlert]:
    """获取情绪急剧变化的股票预警

    当情绪评分在短时间内变化超过 threshold 时触发
    """
    from ..storage import sentiment_store
    from .social_service import SocialService
    from datetime import timedelta

    svc = SocialService()
    now = datetime.now()
    yesterday = now - timedelta(days=1)

    hot_stocks = svc.get_hot_stocks(market=market, limit=50)
    alerts: list[SentimentAlert] = []

    for stock in hot_stocks:
        # Get historical score
        history = sentiment_store.get_daily_scores(
            symbol=stock.symbol, start=yesterday, end=now
        )
        if history:
            prev_score = history[0].get("score", 0)
            current_score = stock.sentiment_score
            change = current_score - prev_score

            if abs(change) >= threshold:
                reason = _determine_reason(stock, change)
                alerts.append(SentimentAlert(
                    symbol=stock.symbol,
                    name=stock.name,
                    current_score=current_score,
                    previous_score=prev_score,
                    change=change,
                    trigger_reason=reason,
                    timestamp=now,
                ))

    alerts.sort(key=lambda a: abs(a.change), reverse=True)
    return alerts


def _determine_reason(stock, change: int) -> str:
    """推断情绪异动原因"""
    if change > 50:
        return "情绪急剧转涨，可能有重大利好"
    elif change > 30:
        return "情绪明显好转"
    elif change < -50:
        return "情绪急剧转跌，可能有重大利空"
    elif change < -30:
        return "情绪明显恶化"
    return "情绪波动超过阈值"
