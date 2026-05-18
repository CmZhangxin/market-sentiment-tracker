"""Market Sentiment Tracker - CLI Entry Point"""

import click
from rich.console import Console

from .commands import news, score, social, overview

console = Console()


@click.group()
@click.version_option(version="0.1.0")
def cli():
    """Market Sentiment Tracker - 多源聚合市场情绪追踪工具

    覆盖 A股、港股、美股的新闻舆情与社交情绪分析。
    所有命令均为只读操作，不涉及任何交易。
    """
    pass


# Register command groups
cli.add_command(news.news_group, "news")
cli.add_command(score.score_group, "score")
cli.add_command(social.social_group, "social")
cli.add_command(overview.overview_group, "overview")


@cli.command("sources")
def list_sources():
    """列出所有数据源及其状态"""
    from .sources import registry
    registry.print_status(console)


@cli.command("rank")
@click.option("--market", type=click.Choice(["cn", "hk", "us"]), required=True)
@click.option("--top", default=20, help="返回前N名")
@click.option("--sort", type=click.Choice(["bullish", "bearish", "change"]), default="bullish")
def rank(market: str, top: int, sort: str):
    """按情绪对股票排名"""
    from .services.ranking import get_sentiment_rank
    result = get_sentiment_rank(market=market, top=top, sort_by=sort)
    console.print(result.to_rich_table())


@cli.command("alert")
@click.option("--market", type=click.Choice(["cn", "hk", "us"]), required=True)
@click.option("--threshold", default=30, help="情绪变化阈值")
def alert(market: str, threshold: int):
    """情绪急剧变化的股票预警"""
    from .services.alert import get_sentiment_alerts
    alerts = get_sentiment_alerts(market=market, threshold=threshold)
    for a in alerts:
        console.print(a.to_rich_panel())


if __name__ == "__main__":
    cli()
