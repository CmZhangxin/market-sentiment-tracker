"""Market Sentiment Tracker - CLI Entry Point"""

import click
from dotenv import load_dotenv
from rich.console import Console

load_dotenv()

console = Console()


@click.group()
@click.version_option(version="0.2.0")
def cli():
    """Market Sentiment Tracker - 财经热点趋势追踪系统

    追踪市场共识的形成、强化和瓦解过程，为投资决策提供趋势信号。
    """
    pass


@cli.command("collect")
@click.option("--schedule", type=click.Choice(["5min", "30min", "daily"]), default=None, help="只执行特定频率的采集器")
def collect(schedule):
    """手动触发采集流水线：采集→NLP标注→入库"""
    from .engine.pipeline import Pipeline

    console.print("[bold]开始采集流水线...[/bold]")

    pipeline = Pipeline(schedule=schedule)
    result = pipeline.run()

    console.print(f"\n[green]✓ 采集完成[/green]")
    console.print(f"  采集信号: {result.total_collected} 条")
    console.print(f"  NLP标注: {result.nlp_analyzed} 条")
    console.print(f"  新入库:   {result.new_stored} 条")

    if result.errors:
        console.print(f"\n[yellow]⚠ 错误 ({len(result.errors)}):[/yellow]")
        for err in result.errors:
            console.print(f"  - {err}")


@cli.command("sources")
def list_sources():
    """列出所有已注册的采集器及状态"""
    from .collectors import registry

    all_collectors = registry._collectors
    available = [c for c in all_collectors if c.is_available()]
    console.print(f"\n[bold]采集器列表 ({len(available)}/{len(all_collectors)} 可用)[/bold]\n")

    layers = [
        ("L1 机构研判", "institutional"),
        ("L2 活跃交易者", "trader"),
        ("L3 财经媒体", "media"),
        ("L4 大众舆论", "public"),
    ]
    for label, layer in layers:
        group = [c for c in all_collectors if c.source_layer == layer]
        if not group:
            continue
        console.print(f"  [bold cyan]{label}[/bold cyan]")
        for c in group:
            if c.is_available():
                status = "[green]✓[/green]"
            else:
                status = "[red]✗[/red]"
            console.print(f"    {status} {c.name}  频率={c.schedule}  可信度={c.credibility}")
        console.print()


@cli.command("db")
def db_stats():
    """查看数据库统计信息"""
    from .store import get_db, SignalStore

    conn = get_db()
    store = SignalStore(conn)
    count_24h = store.get_count_since(hours=24)
    count_all = store.get_count_since(hours=24 * 365)
    recent = store.get_recent(limit=5)
    conn.close()

    console.print(f"\n[bold]数据库统计:[/bold]")
    console.print(f"  最近24h信号: {count_24h} 条")
    console.print(f"  总计信号:    {count_all} 条")

    if recent:
        console.print(f"\n[bold]最近信号:[/bold]")
        for sig in recent:
            score_str = f"{sig.sentiment_score:+.2f}" if sig.sentiment_score else "N/A"
            console.print(f"  [{sig.source}] {sig.title[:50]}  ({score_str})")


@cli.command("login")
@click.argument("platform", type=click.Choice(["xiaohongshu", "xhs"]))
def login(platform):
    """扫码登录社交平台（弹出浏览器窗口）"""
    if platform in ("xiaohongshu", "xhs"):
        from .collectors.public.xiaohongshu import login as xhs_login
        success = xhs_login()
        if success:
            console.print("[green]✓ 小红书登录成功，后续采集将自动使用此 session[/green]")
        else:
            console.print("[red]✗ 登录失败，请重试[/red]")


if __name__ == "__main__":
    cli()
