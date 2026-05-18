"""Market overview commands"""

import click
from rich.console import Console
from rich.panel import Panel
from rich.columns import Columns
from rich.table import Table

console = Console()


@click.group("overview")
def overview_group():
    """市场概览"""
    pass


@overview_group.command("market")
@click.option("--market", type=click.Choice(["cn", "hk", "us"]), required=True)
def market_overview(market: str):
    """市场整体情绪仪表盘"""
    from ..services.overview_service import OverviewService
    svc = OverviewService()
    data = svc.get_market_overview(market=market)

    market_names = {"cn": "A股", "hk": "港股", "us": "美股"}

    # Overall sentiment gauge
    score = data.overall_score
    if score >= 60:
        color, emoji = "bold green", "🟢"
    elif score >= 20:
        color, emoji = "green", "🟡"
    elif score >= -19:
        color, emoji = "yellow", "⚪"
    elif score >= -59:
        color, emoji = "red", "🟠"
    else:
        color, emoji = "bold red", "🔴"

    header = Panel(
        f"{emoji} [{color}]整体情绪: {score:+d}[/{color}]  "
        f"({data.sentiment_label})\n\n"
        f"📰 新闻情绪: {data.news_sentiment:+d}  |  "
        f"💬 社交情绪: {data.social_sentiment:+d}  |  "
        f"📊 资金情绪: {data.flow_sentiment:+d}\n\n"
        f"[dim]覆盖 {data.stock_count} 只股票 | "
        f"分析 {data.news_count:,} 篇新闻 + {data.social_count:,} 条社交数据 | "
        f"更新: {data.updated_at.strftime('%H:%M')}[/dim]",
        title=f"[bold]{market_names[market]} 市场情绪仪表盘[/bold]",
    )
    console.print(header)

    # Top movers
    if data.top_bullish:
        console.print("\n[green bold]📈 最看涨 Top 5[/green bold]")
        for s in data.top_bullish[:5]:
            console.print(f"  [green]{s.symbol}[/green] {s.name}  情绪: {s.score:+d}  热度: {'🔥' * s.heat}")

    if data.top_bearish:
        console.print("\n[red bold]📉 最看跌 Top 5[/red bold]")
        for s in data.top_bearish[:5]:
            console.print(f"  [red]{s.symbol}[/red] {s.name}  情绪: {s.score:+d}")

    # Hot sectors
    if data.hot_sectors:
        console.print("\n[bold]🏷️ 热门板块[/bold]")
        for sec in data.hot_sectors[:5]:
            color = "green" if sec.score >= 0 else "red"
            console.print(f"  [{color}]●[/{color}] {sec.name}  {sec.score:+d}")

    console.print()
