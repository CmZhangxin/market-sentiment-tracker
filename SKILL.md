# Market Sentiment Tracker

A read-only market sentiment analysis skill for A-shares, Hong Kong stocks, and US equities. Aggregates news and social media data from multiple sources to provide sentiment scoring, trend tracking, and ranked insights.

## When to Use

Trigger this skill when the user mentions any of:
- 市场情绪、舆情分析、sentiment analysis
- 看涨看跌、bullish bearish
- 新闻聚合、news aggregation
- 股票舆情、stock sentiment
- 热门话题、trending topics
- 情绪趋势、sentiment trend
- A股情绪、港股情绪、美股情绪

## Commands

All commands are **read-only** and do not perform any trading operations.

### News Commands

| User Intent | Command | Description |
|-------------|---------|-------------|
| 获取最新市场新闻 | `sentiment news latest --market <cn\|hk\|us>` | 拉取指定市场最新新闻，含情绪标注 |
| 按股票查新闻 | `sentiment news by-stock --symbol <code>` | 按股票代码筛选相关新闻 |
| 关键词搜索 | `sentiment news search --query <keyword>` | 通过关键词搜索新闻 |
| 按情绪筛选 | `sentiment news by-mood --mood <bullish\|bearish\|neutral>` | 根据情绪标签筛选 |
| 新闻详情 | `sentiment news detail --id <news_id>` | 查看新闻全文与分析 |

### Sentiment Commands

| User Intent | Command | Description |
|-------------|---------|-------------|
| 个股情绪快照 | `sentiment score --symbol <code>` | 获取某只股票的综合市场情绪评分 |
| 情绪趋势 | `sentiment trend --symbol <code> --period <7d\|30d\|90d>` | 查看情绪随时间变化趋势 |
| 情绪排名 | `sentiment rank --market <cn\|hk\|us> --top <N>` | 按情绪对股票排名（最看涨/最看跌） |
| 板块情绪 | `sentiment sector --market <cn\|hk\|us>` | 按行业板块聚合情绪 |

### Social Commands

| User Intent | Command | Description |
|-------------|---------|-------------|
| 社交热度 | `sentiment social hot --market <cn\|hk\|us>` | 社交媒体讨论热度排行 |
| 社交情绪 | `sentiment social mood --symbol <code>` | 某只股票的社交媒体情绪分布 |
| 热门话题 | `sentiment social topics --market <cn\|hk\|us>` | 当前投资热门话题/概念 |

### Overview Commands

| User Intent | Command | Description |
|-------------|---------|-------------|
| 市场概览 | `sentiment overview --market <cn\|hk\|us>` | 市场整体情绪仪表盘 |
| 情绪异动 | `sentiment alert --market <cn\|hk\|us>` | 情绪急剧变化的股票预警 |
| 数据源状态 | `sentiment sources` | 列出所有数据源及其状态 |

## Market Codes

- `cn` — A股（上证 + 深证）
- `hk` — 港股（恒生）
- `us` — 美股（NYSE + NASDAQ）

## Symbol Format

- A股: `600519`（纯数字）或 `SH600519` / `SZ000001`
- 港股: `00700` 或 `HK00700`
- 美股: `AAPL`（标准 ticker）

## Data Sources

### 新闻源
| Source | Market | Type |
|--------|--------|------|
| 财联社 (cls.cn) | CN | 快讯/7×24 |
| 东方财富 (eastmoney) | CN/HK | 要闻/研报 |
| 雪球 (xueqiu) | CN/HK/US | 深度观点 |

### 社交平台
| Source | Market | 特点 | 用户画像 |
|--------|--------|------|---------|
| 东方财富股吧 | CN | A股第一大散户社区，个股讨论区 | 散户为主，短线情绪 |
| 雪球 | CN/HK/US | 价值投资者聚集，长文分析 | 中产/专业投资者 |
| 微博财经 | CN/HK | 财经大V+官媒+散户热搜 | 泛投资者，舆论风向标 |
| 同花顺 | CN | 热股榜+概念板块+问财 | 散户，技术面爱好者 |
| 富途牛牛/moomoo | HK/US | 港美股中文社区 | 港美股投资者 |
| 抖音财经 | CN | 短视频/直播评论区情绪 | 新生代散户，情绪拐点 |
| 小红书理财 | CN/HK | 基金定投/理财入门讨论 | 年轻投资者，基民情绪 |

> 全部为国内平台，无需海外账号。

## Sentiment Scoring

情绪评分采用 -100 到 +100 的标准化评分：
- `+60 ~ +100`: 极度看涨 (Very Bullish)
- `+20 ~ +59`: 偏看涨 (Bullish)
- `-19 ~ +19`: 中性 (Neutral)
- `-59 ~ -20`: 偏看跌 (Bearish)
- `-100 ~ -60`: 极度看跌 (Very Bearish)

## Configuration

大部分数据源**零配置**即可使用（财联社/东方财富/同花顺/微博/抖音/小红书均无需 Key）。

可选配置（提升覆盖和精度）：

```bash
# 雪球 Cookie（浏览器登录后从 DevTools → Application → Cookies 复制）
export SENTIMENT_XUEQIU_COOKIE="your-xueqiu-cookie"

# 富途 Token（可选，港美股社区）
export SENTIMENT_FUTU_TOKEN="your-futu-api-token"

# LLM 情绪分析（可选，最高精度；支持 DeepSeek/通义千问等兼容接口）
export SENTIMENT_OPENAI_KEY="your-key"
export SENTIMENT_OPENAI_BASE_URL="https://api.deepseek.com/v1"  # 可选

# Redis 缓存（可选，生产环境建议）
export SENTIMENT_REDIS_URL="redis://localhost:6379"
```
