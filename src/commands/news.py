"""News-related commands"""

import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

console = Console()


@click.group("news")
def news_group():
    """新闻聚合与情绪标注"""
    pass


@news_group.command("latest")
@click.option("--market", type=click.Choice(["cn", "hk", "us"]), required=True, help="市场代码")
@click.option("--limit", default=20, help="返回条数")
def latest(market: str, limit: int):
    """获取指定市场最新新闻，含情绪标注"""
    from ..services.news_service import NewsService
    svc = NewsService()
    articles = svc.get_latest(market=market, limit=limit)

    table = Table(title=f"[bold]{market.upper()} 最新新闻[/bold]", show_lines=True)
    table.add_column("时间", style="dim", width=16)
    table.add_column("标题", width=50)
    table.add_column("情绪", width=8, justify="center")
    table.add_column("来源", width=10)

    for a in articles:
        mood_color = {"bullish": "green", "bearish": "red", "neutral": "yellow"}.get(a.sentiment, "white")
        table.add_row(
            a.published_at.strftime("%m-%d %H:%M"),
            a.title[:48],
            f"[{mood_color}]{a.sentiment_label}[/{mood_color}]",
            a.source_name,
        )
    console.print(table)


@news_group.command("by-stock")
@click.option("--symbol", required=True, help="股票代码 (如 600519, AAPL, 00700)")
@click.option("--limit", default=15)
def by_stock(symbol: str, limit: int):
    """按股票代码筛选相关新闻"""
    from ..services.news_service import NewsService
    svc = NewsService()
    articles = svc.get_by_stock(symbol=symbol, limit=limit)

    for a in articles:
        mood_color = {"bullish": "green", "bearish": "red", "neutral": "yellow"}.get(a.sentiment, "white")
        console.print(Panel(
            f"[dim]{a.published_at.strftime('%Y-%m-%d %H:%M')}[/dim] | "
            f"[{mood_color}]{a.sentiment_label}[/{mood_color}] | {a.source_name}\n\n"
            f"{a.summary[:120]}",
            title=f"[bold]{a.title}[/bold]",
            border_style=mood_color,
        ))


@news_group.command("search")
@click.option("--query", "-q", required=True, help="搜索关键词")
@click.option("--market", type=click.Choice(["cn", "hk", "us", "all"]), default="all")
@click.option("--limit", default=20)
def search(query: str, market: str, limit: int):
    """通过关键词搜索新闻"""
    from ..services.news_service import NewsService
    svc = NewsService()
    articles = svc.search(query=query, market=market if market != "all" else None, limit=limit)

    table = Table(title=f"搜索结果: '{query}'")
    table.add_column("时间", width=12)
    table.add_column("市场", width=4)
    table.add_column("标题", width=48)
    table.add_column("情绪", width=8)

    for a in articles:
        mood_color = {"bullish": "green", "bearish": "red", "neutral": "yellow"}.get(a.sentiment, "white")
        table.add_row(
            a.published_at.strftime("%m-%d %H:%M"),
            a.market.upper(),
            a.title[:46],
            f"[{mood_color}]{a.sentiment_label}[/{mood_color}]",
        )
    console.print(table)


@news_group.command("by-mood")
@click.option("--mood", type=click.Choice(["bullish", "bearish", "neutral"]), required=True)
@click.option("--market", type=click.Choice(["cn", "hk", "us"]), required=True)
@click.option("--limit", default=20)
def by_mood(mood: str, market: str, limit: int):
    """根据情绪标签筛选新闻"""
    from ..services.news_service import NewsService
    svc = NewsService()
    articles = svc.get_by_sentiment(sentiment=mood, market=market, limit=limit)

    mood_zh = {"bullish": "看涨", "bearish": "看跌", "neutral": "中性"}[mood]
    console.print(f"\n[bold]{market.upper()} - {mood_zh}新闻 (共{len(articles)}条)[/bold]\n")
    for a in articles:
        console.print(f"  • [{a.published_at.strftime('%m-%d %H:%M')}] {a.title}")


@news_group.command("detail")
@click.option("--id", "news_id", required=True, help="新闻ID")
def detail(news_id: str):
    """查看新闻全文与分析"""
    from ..services.news_service import NewsService
    svc = NewsService()
    article = svc.get_detail(news_id=news_id)

    if not article:
        console.print("[red]未找到该新闻[/red]")
        return

    console.print(Panel(
        f"[dim]发布时间: {article.published_at}[/dim]\n"
        f"[dim]来源: {article.source_name} | 市场: {article.market.upper()}[/dim]\n"
        f"[dim]关联股票: {', '.join(article.related_symbols)}[/dim]\n\n"
        f"{article.content}\n\n"
        f"[bold]情绪分析:[/bold] {article.sentiment_label} (评分: {article.sentiment_score:+.1f})\n"
        f"[bold]关键词:[/bold] {', '.join(article.keywords)}",
        title=f"[bold]{article.title}[/bold]",
    ))
