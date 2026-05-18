"""Social media sentiment commands"""

import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

console = Console()


@click.group("social")
def social_group():
    """社交媒体情绪分析"""
    pass


@social_group.command("hot")
@click.option("--market", type=click.Choice(["cn", "hk", "us"]), required=True)
@click.option("--limit", default=20)
def hot(market: str, limit: int):
    """社交媒体讨论热度排行"""
    from ..services.social_service import SocialService
    svc = SocialService()
    items = svc.get_hot_stocks(market=market, limit=limit)

    table = Table(title=f"[bold]{market.upper()} 社交热度排行[/bold]")
    table.add_column("#", width=4, justify="right")
    table.add_column("股票", width=16)
    table.add_column("讨论量", width=10, justify="right")
    table.add_column("情绪", width=10, justify="center")
    table.add_column("热词", width=30)

    for i, item in enumerate(items, 1):
        color = "green" if item.sentiment_score >= 20 else ("red" if item.sentiment_score <= -20 else "yellow")
        table.add_row(
            str(i),
            f"{item.name} ({item.symbol})",
            f"{item.mention_count:,}",
            f"[{color}]{item.sentiment_score:+d}[/{color}]",
            ", ".join(item.keywords[:3]),
        )
    console.print(table)


@social_group.command("mood")
@click.option("--symbol", required=True, help="股票代码")
def mood(symbol: str):
    """某只股票的社交媒体情绪分布"""
    from ..services.social_service import SocialService
    svc = SocialService()
    result = svc.get_mood_distribution(symbol=symbol)

    total = result.bullish + result.bearish + result.neutral
    if total == 0:
        console.print("[dim]暂无足够社交数据[/dim]")
        return

    bull_pct = result.bullish / total * 100
    bear_pct = result.bearish / total * 100
    neut_pct = result.neutral / total * 100

    bull_bar = "█" * int(bull_pct / 2)
    bear_bar = "█" * int(bear_pct / 2)
    neut_bar = "█" * int(neut_pct / 2)

    console.print(Panel(
        f"[green]看涨 {bull_pct:.1f}%[/green]  {bull_bar}\n"
        f"[yellow]中性 {neut_pct:.1f}%[/yellow]  {neut_bar}\n"
        f"[red]看跌 {bear_pct:.1f}%[/red]  {bear_bar}\n\n"
        f"总讨论数: {total:,} | 数据源: {', '.join(result.sources)}\n"
        f"[dim]统计周期: 最近24小时[/dim]",
        title=f"[bold]{result.symbol_name} ({symbol}) 社交情绪分布[/bold]",
    ))


@social_group.command("topics")
@click.option("--market", type=click.Choice(["cn", "hk", "us"]), required=True)
@click.option("--limit", default=10)
def topics(market: str, limit: int):
    """当前投资热门话题/概念"""
    from ..services.social_service import SocialService
    svc = SocialService()
    items = svc.get_trending_topics(market=market, limit=limit)

    console.print(f"\n[bold]{market.upper()} 热门投资话题[/bold]\n")
    for i, t in enumerate(items, 1):
        color = "green" if t.sentiment_score >= 20 else ("red" if t.sentiment_score <= -20 else "yellow")
        console.print(
            f"  {i:2d}. [{color}]●[/{color}] [bold]{t.topic}[/bold]  "
            f"讨论量 {t.mention_count:,}  "
            f"相关: {', '.join(t.related_symbols[:3])}"
        )
    console.print()
