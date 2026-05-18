# Market Sentiment Tracker

**多源聚合市场情绪追踪 Agent Skill** — 覆盖 A股、港股、美股

类似 OKX Sentiment Tracker 的架构，但面向股票市场。所有操作只读，不涉及任何交易。

## 架构概览

```
┌─────────────────────────────────────────────────────────┐
│                    CLI Layer (click)                      │
│  sentiment news | score | social | overview | rank | alert│
└───────────────────────────┬─────────────────────────────┘
                            │
┌───────────────────────────┴─────────────────────────────┐
│                  Service Layer                            │
│  NewsService | SentimentService | SocialService | Overview│
└───────────────────────────┬─────────────────────────────┘
                            │
┌───────────────────────────┴─────────────────────────────┐
│                 Analyzer (NLP Engine)                     │
│  LLM → FinBERT → SnowNLP → Keyword (fallback chain)    │
└───────────────────────────┬─────────────────────────────┘
                            │
┌───────────────────────────┴─────────────────────────────┐
│              Data Source Layer (pluggable)                │
│  财联社 | 东方财富 | 雪球 | NewsAPI | StockTwits         │
│  (可扩展: 新浪/富途/Reddit/Twitter)                      │
└─────────────────────────────────────────────────────────┘
```

## 快速开始

### 1. 安装依赖

```bash
cd market-sentiment-tracker
pip install -r requirements.txt
```

### 2. 配置环境变量

```bash
cp .env.example .env
# 编辑 .env 填入你的 API Key
```

最小配置（无需任何 Key 即可使用财联社/东方财富/雪球）：
- 财联社/东方财富：无需 Key
- 雪球：需要 Cookie（浏览器登录后获取）
- NewsAPI：需要免费 Key（https://newsapi.org 注册）
- StockTwits：无需 Key（有 Rate Limit）

### 3. 运行

```bash
# 作为 CLI 工具
python -m src.cli news latest --market cn
python -m src.cli score get --symbol 600519
python -m src.cli social hot --market us
python -m src.cli overview market --market cn

# 情绪排名
python -m src.cli rank --market cn --top 10 --sort bullish

# 情绪异动预警
python -m src.cli alert --market cn --threshold 30
```

### 4. 作为 Agent Skill 安装

```bash
# 复制到 skills 目录
cp -r . ~/.codebuddy/skills/market-sentiment-tracker/

# 或使用 skills CLI
npx skills add <your-github-repo> --skill market-sentiment-tracker
```

## 命令速查

| 命令 | 功能 | 示例 |
|------|------|------|
| `news latest` | 最新新闻 | `--market cn` |
| `news by-stock` | 个股新闻 | `--symbol 600519` |
| `news search` | 搜索新闻 | `--query AI芯片` |
| `news by-mood` | 按情绪筛选 | `--mood bullish --market us` |
| `score get` | 情绪评分 | `--symbol AAPL` |
| `score trend` | 情绪趋势 | `--symbol 00700 --period 30d` |
| `score sector` | 板块情绪 | `--market cn` |
| `social hot` | 社交热度 | `--market us` |
| `social mood` | 情绪分布 | `--symbol TSLA` |
| `social topics` | 热门话题 | `--market cn` |
| `overview market` | 市场仪表盘 | `--market cn` |
| `rank` | 情绪排名 | `--market cn --sort bullish` |
| `alert` | 异动预警 | `--market cn --threshold 30` |
| `sources` | 数据源状态 | - |

## NLP 情绪分析策略

采用 **降级链** 模式，按优先级自动选择最佳可用策略：

1. **LLM (GPT-4o-mini)** — 最准，需要 OpenAI Key
2. **FinBERT / Chinese-FinBERT** — 金融领域专用模型，需要 GPU
3. **SnowNLP + 关键词增强** — 中文情绪分析，CPU 即可，速度快
4. **关键词匹配** — 终极兜底，零依赖

## 扩展新数据源

实现 `BaseNewsSource` 或 `BaseSocialSource` 接口即可：

```python
from src.sources import BaseNewsSource

class MySource(BaseNewsSource):
    name = "我的数据源"
    markets = ["cn"]

    def fetch_latest(self, market, limit=20):
        ...
    def fetch_by_symbol(self, symbol, limit=15):
        ...
    def search(self, query, limit=20):
        ...
```

然后在 `src/sources/__init__.py` 的 `_initialize_sources` 中注册。

## 项目结构

```
market-sentiment-tracker/
├── SKILL.md            # Skill 定义（AI Agent 调用入口）
├── _meta.json          # Skill 元数据
├── README.md           # 本文件
├── requirements.txt    # Python 依赖
├── package.json        # 入口配置
└── src/
    ├── cli.py          # CLI 入口（click）
    ├── models.py       # 数据模型（dataclass）
    ├── analyzer.py     # NLP 情绪分析引擎
    ├── cache.py        # 内存缓存
    ├── storage.py      # 历史数据持久化
    ├── commands/       # CLI 命令组
    │   ├── news.py     # 新闻命令
    │   ├── score.py    # 评分命令
    │   ├── social.py   # 社交命令
    │   └── overview.py # 概览命令
    ├── services/       # 业务服务层
    │   ├── news_service.py
    │   ├── sentiment_service.py
    │   ├── social_service.py
    │   ├── overview_service.py
    │   ├── ranking.py
    │   └── alert.py
    └── sources/        # 数据源层（可插拔）
        ├── __init__.py     # 注册中心 + 抽象基类
        ├── cls_source.py       # 财联社
        ├── eastmoney_source.py # 东方财富
        ├── xueqiu_source.py    # 雪球
        ├── newsapi_source.py   # NewsAPI
        └── stocktwits_source.py# StockTwits
```

## License

MIT
