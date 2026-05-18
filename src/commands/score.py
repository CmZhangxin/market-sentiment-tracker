"""Sentiment score commands"""

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()


@click.group("score")
def score_group():
    """情绪评分与趋势"""
    pass


@score_group.command("get")
@click.option("--symbol", required=True, help="股票代码")
def get_score(symbol: str):
    """获取某只股票的综合市场情绪评分"""
    from ..services.sentiment_service import SentimentService
    svc = SentimentService()
    result = svc.get_score(symbol=symbol)

    score = result.score
    if score >= 60:
        color, label = "bold green", "极度看涨"
    elif score >= 20:
        color, label = "green", "偏看涨"
    elif score >= -19:
        color, label = "yellow", "中性"
    elif score >= -59:
        color, label = "red", "偏看跌"
    else:
        color, label = "bold red", "极度看跌"

    console.print(Panel(
        f"[{color}]{score:+d}[/{color}]  {label}\n\n"
        f"📰 新闻情绪: {result.news_score:+.1f} (基于{result.news_count}篇)\n"
        f"💬 社交情绪: {result.social_score:+.1f} (基于{result.social_count}条)\n"
        f"📊 分析师情绪: {result.analyst_score:+.1f}\n\n"
        f"[dim]更新时间: {result.updated_at.strftime('%Y-%m-%d %H:%M')}[/dim]",
        title=f"[bold]{result.symbol_name} ({symbol})[/bold] 情绪快照",
    ))


@score_group.command("trend")
@click.option("--symbol", required=True, help="股票代码")
@click.option("--period", type=click.Choice(["7d", "30d", "90d"]), default="30d")
def trend(symbol: str, period: str):
    """查看情绪随时间变化趋势"""
    from ..services.sentiment_service import SentimentService
    svc = SentimentService()
    points = svc.get_trend(symbol=symbol, period=period)

    console.print(f"\n[bold]{symbol} 情绪趋势 ({period})[/bold]\n")

    # Simple ASCII sparkline
    max_score = max(p.score for p in points) if points else 0
    min_score = min(p.score for p in points) if points else 0

    for p in points[-20:]:  # Show last 20 data points
        bar_len = int((p.score - min_score) / max(max_score - min_score, 1) * 30)
        color = "green" if p.score >= 0 else "red"
        console.print(
            f"  {p.date.strftime('%m-%d')} [{color}]{'█' * bar_len}[/{color}] {p.score:+d}"
        )

    if points:
        latest = points[-1].score
        earliest = points[0].score
        change = latest - earliest
        console.print(f"\n  变化: {change:+d} | 最高: {max_score:+d} | 最低: {min_score:+d}")


@score_group.command("sector")
@click.option("--market", type=click.Choice(["cn", "hk", "us"]), required=True)
def sector(market: str):
    """按行业板块聚合情绪"""
    from ..services.sentiment_service import SentimentService
    svc = SentimentService()
    sectors = svc.get_sector_sentiment(market=market)

    table = Table(title=f"[bold]{market.upper()} 板块情绪[/bold]")
    table.add_column("板块", width=16)
    table.add_column("情绪评分", width=10, justify="center")
    table.add_column("趋势", width=8, justify="center")
    table.add_column("热度", width=8, justify="center")

    for s in sectors:
        color = "green" if s.score >= 20 else ("red" if s.score <= -20 else "yellow")
        trend_icon = "↑" if s.trend > 0 else ("↓" if s.trend < 0 else "→")
        table.add_row(
            s.name,
            f"[{color}]{s.score:+d}[/{color}]",
            f"[{color}]{trend_icon}[/{color}]",
            "🔥" * min(s.heat_level, 5),
        )
    console.print(table)
