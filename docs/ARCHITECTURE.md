# Market Sentiment Tracker — 系统架构 v3.0

> **一句话定位**：财经热点趋势追踪系统 — 追踪市场共识的形成、强化和瓦解过程，为投资决策提供趋势信号。

---

## 一、产品核心思路

### 要解决的问题

| 层级 | 问题 | 输出 |
|------|------|------|
| L1 | 现在市场在聊什么 | 热点事件列表 |
| L2 | 市场什么态度 | 共识方向(看涨/看跌/分歧) |
| L3 | 共识有多强 | 共识强度(参与人数/讨论量) |
| L4 | 共识在变强还是变弱 | 趋势曲线(升温/高峰/降温) |
| L5 | 聪明钱怎么看 | KOL/机构观点 |

### 共识策略逻辑

```
共识形成 = 热度升温 + 情绪一致性增强 → 趋势启动信号
共识瓦解 = 分歧加大 + 热度下降       → 趋势反转信号
```

### 场景串联（茅台调价为例）

```
Day0 00:30  L1:财联社快讯"茅台第三次调价"         → 热点发现
Day0 09:00  L3:人气榜升至#5，讨论量激增           → 共识强度在增加
Day0 10:00  L2:NLP标注偏看跌(-25)，分歧度高       → 共识方向=看跌但分歧
Day0 10:00  L4:微博热搜上榜，热度斜率+16/h       → 高潮期（扩散到大众）
Day0 12:00  L2:盘中翻红，情绪转正(+10)            → 共识方向反转
Day0 14:00  L5:研报"维持买入"，小红书但斌看好AI   → 聪明钱仍看好
Day1        L4:人气榜跌出Top20，信号量回归        → 衰退期，事件消化完毕
```

---

## 二、分层架构

```
┌─────────────────────────────────────────────────────────────────────┐
│                         Interface Layer                               │
│                                                                       │
│   CLI (click+rich)     HTML Report     Agent Skill     Automation    │
└──────────────────────────────┬────────────────────────────────────────┘
                               │
┌──────────────────────────────┴────────────────────────────────────────┐
│                         Application Layer                              │
│                                                                        │
│   EventTracker    TrendEngine    ConsensusEngine    AlertEngine       │
│   (事件追踪)      (趋势计算)     (共识度量)         (异动预警)         │
└──────────────────────────────┬────────────────────────────────────────┘
                               │
┌──────────────────────────────┴────────────────────────────────────────┐
│                         Domain Layer                                    │
│                                                                        │
│   Signal    Event    TrendPoint    Consensus    Alert    Watchlist    │
│   (信号)    (事件)   (趋势点)      (共识)       (预警)   (追踪列表)    │
└──────────────────────────────┬────────────────────────────────────────┘
                               │
┌──────────────────────────────┴────────────────────────────────────────┐
│                         Infrastructure Layer                            │
│                                                                        │
│   Collectors        Analyzer        Store          Scheduler           │
│   (数据采集器)      (NLP分析)       (SQLite)       (定时调度)           │
└───────────────────────────────────────────────────────────────────────┘
```

---

## 三、代码结构

```
market-sentiment-tracker/
│
├── docs/
│   ├── ARCHITECTURE.md          ← 本文件
│   └── DATA_SOURCES.md          ← 数据源价值梳理
│
├── src/
│   ├── __init__.py
│   │
│   ├── domain/                  ← 领域模型（纯数据结构，无依赖）
│   │   ├── __init__.py
│   │   ├── signal.py            ← Signal dataclass
│   │   ├── event.py             ← Event dataclass
│   │   ├── trend.py             ← TrendPoint, TrendResult
│   │   ├── consensus.py         ← Consensus dataclass
│   │   └── alert.py             ← Alert dataclass
│   │
│   ├── collectors/              ← 数据采集器（每个数据源一个文件，可独立测试）
│   │   ├── __init__.py          ← CollectorRegistry 注册中心
│   │   ├── base.py              ← BaseCollector 抽象接口
│   │   ├── cls.py               ← 财联社电报 ✅
│   │   ├── eastmoney_news.py    ← 东方财富快讯 ✅
│   │   ├── eastmoney_rank.py    ← 东方财富人气榜 ✅
│   │   ├── eastmoney_report.py  ← 东方财富研报 ✅
│   │   ├── xueqiu.py            ← 雪球选股器/社区
│   │   ├── xiaohongshu.py       ← 小红书KOL ✅(需签名)
│   │   ├── weibo_hot.py         ← 微博热搜 (hot-radar)
│   │   ├── baidu_hot.py         ← 百度热搜 (hot-radar)
│   │   ├── douyin_hot.py        ← 抖音热搜 (hot-radar)
│   │   └── toutiao_hot.py       ← 今日头条 (hot-radar)
│   │
│   ├── analyzer/                ← 分析引擎（NLP + 趋势计算 + 聚类）
│   │   ├── __init__.py
│   │   ├── sentiment.py         ← 情绪分析器（SnowNLP/LLM 降级链）
│   │   ├── keywords.py          ← 关键词提取（jieba + TF-IDF）
│   │   ├── clustering.py        ← 事件聚类（相似信号→事件）
│   │   └── trend.py             ← 趋势计算（MA/斜率/峰值/阶段判断）
│   │
│   ├── engine/                  ← 应用引擎（编排采集+分析+存储）
│   │   ├── __init__.py
│   │   ├── event_tracker.py     ← 事件追踪：信号→聚类→事件→更新生命周期
│   │   ├── trend_engine.py      ← 趋势引擎：事件→时序聚合→阶段判断
│   │   ├── consensus_engine.py  ← 共识引擎：方向+强度+一致性三维度量
│   │   └── alert_engine.py      ← 预警引擎：热度突增/情绪骤变/跨平台扩散
│   │
│   ├── store/                   ← 持久化层（SQLite）
│   │   ├── __init__.py
│   │   ├── db.py                ← 数据库连接+建表
│   │   ├── signal_store.py      ← signals 表 CRUD
│   │   ├── event_store.py       ← events 表 CRUD
│   │   ├── trend_store.py       ← trend_points 表 CRUD
│   │   ├── alert_store.py       ← alerts 表 CRUD
│   │   └── watchlist_store.py   ← watchlist 表 CRUD
│   │
│   ├── scheduler/               ← 定时调度
│   │   ├── __init__.py
│   │   └── jobs.py              ← 采集任务定义（频率+执行逻辑）
│   │
│   ├── interface/               ← 对外接口层
│   │   ├── __init__.py
│   │   ├── cli.py               ← CLI 入口（click）
│   │   ├── commands/            ← CLI 子命令
│   │   │   ├── events.py        ← sentiment events / event "茅台"
│   │   │   ├── hot.py           ← sentiment hot
│   │   │   ├── track.py         ← sentiment track "AI芯片"
│   │   │   ├── alerts.py        ← sentiment alerts
│   │   │   ├── report.py        ← sentiment report
│   │   │   └── sources.py       ← sentiment sources
│   │   └── report/             ← HTML 报告生成
│   │       ├── generator.py     ← JSON→HTML 报告
│   │       └── template.html    ← ECharts 模板
│   │
│   └── config.py                ← 全局配置（env 读取）
│
├── scripts/
│   ├── collect_once.py          ← 手动触发一次全量采集
│   ├── migrate_db.py            ← 数据库迁移脚本
│   └── export_report.py         ← 导出HTML报告
│
├── tests/
│   ├── test_collectors/         ← 每个采集器独立测试
│   ├── test_analyzer/           ← 分析器单元测试
│   └── test_engine/             ← 引擎集成测试
│
├── SKILL.md                     ← Agent Skill 定义
├── _meta.json                   ← Skill 元数据
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## 四、各层职责边界

### Infrastructure Layer（基础设施层）

**原则**：不包含业务逻辑，只负责数据的获取、分析、存储。

| 模块 | 职责 | 依赖 |
|------|------|------|
| `collectors/*` | 从外部数据源拉取原始数据，标准化为 `Signal` | httpx, 外部API |
| `analyzer/*` | 对文本做 NLP 分析、对时序做数学计算 | snownlp, jieba |
| `store/*` | SQLite CRUD 操作 | sqlite3 |
| `scheduler/*` | 定时任务调度 | 无（或 schedule 库） |

### Domain Layer（领域层）

**原则**：纯 dataclass，无任何 IO 操作，可独立单测。

```python
# domain/signal.py
@dataclass
class Signal:
    id: str
    source: str          # 财联社 / 东方财富 / 微博热搜 ...
    source_type: str     # news / rank / hot_search / kol
    market: str          # cn / hk
    title: str
    content: str | None
    published_at: datetime
    sentiment: str | None       # bullish / bearish / neutral
    sentiment_score: float | None  # -100 ~ +100
    symbols: list[str]          # 关联股票代码
    heat: int                   # 热度值（讨论量/点赞/热搜值）
    url: str | None

# domain/event.py
@dataclass
class Event:
    id: str
    topic: str                  # "茅台年内第三次调价"
    keywords: list[str]         # ["茅台", "调价", "涨价"]
    stage: str                  # emerging / fermenting / peak / declining / faded
    direction: str              # heating / stable / cooling
    consensus: Consensus
    first_seen: datetime
    peak_time: datetime | None
    last_signal_at: datetime
    signal_count: int
    platforms: list[str]        # 出现在哪些平台
    propagation: dict[str, datetime]  # 平台→首次出现时间

# domain/consensus.py
@dataclass
class Consensus:
    direction: float            # -100~+100 共识方向（正=看涨）
    strength: float             # 0~100 共识强度（参与度）
    coherence: float            # 0~1 共识一致性（1=完全一致）
    
    @property
    def label(self) -> str:
        if self.coherence < 0.4:
            return "高度分歧"
        if self.direction > 30:
            return "看涨共识"
        if self.direction < -30:
            return "看跌共识"
        return "中性/弱共识"
```

### Application Layer（应用层/引擎层）

**原则**：编排 Infrastructure 层的能力，产出 Domain 层的对象。

| 引擎 | 输入 | 输出 | 核心逻辑 |
|------|------|------|---------|
| `EventTracker` | signals[] | Event[] | 关键词聚类→事件识别→生命周期更新 |
| `TrendEngine` | event + signals[] | TrendPoint[] | 时间分桶→MA平滑→斜率→阶段判断 |
| `ConsensusEngine` | event + signals[] | Consensus | 方向=avg(sentiment)，强度=normalize(heat)，一致性=1-std |
| `AlertEngine` | signals[] + events[] | Alert[] | 热度突增/情绪骤变/跨平台扩散检测 |

### Interface Layer（接口层）

**原则**：薄层，只做参数解析和结果格式化，不包含业务逻辑。

---

## 五、Collector 设计（关键解耦点）

### 统一接口

```python
# collectors/base.py
class BaseCollector(ABC):
    """数据采集器基类"""
    
    name: str                   # "财联社" / "东方财富人气榜"
    source_type: str            # "news" / "rank" / "hot_search" / "kol" / "report"
    market: list[str]           # ["cn"] / ["cn", "hk"]
    schedule: str               # "5min" / "30min" / "daily"
    
    @abstractmethod
    def collect(self) -> list[Signal]:
        """采集并返回标准化信号列表"""
        ...
    
    def is_available(self) -> bool:
        """检查是否可用（凭证是否配置等）"""
        return True
```

### 每个采集器独立、自包含

```python
# collectors/cls.py
class ClsCollector(BaseCollector):
    name = "财联社"
    source_type = "news"
    market = ["cn"]
    schedule = "5min"
    
    def collect(self) -> list[Signal]:
        """拉取最新电报，转换为 Signal 列表"""
        resp = self.client.get(...)
        return [self._to_signal(item) for item in items]
    
    def _to_signal(self, raw: dict) -> Signal:
        return Signal(
            id=f"cls:{raw['id']}",
            source=self.name,
            source_type=self.source_type,
            ...
        )
```

### Collector Registry

```python
# collectors/__init__.py
class CollectorRegistry:
    """采集器注册中心 — 按 schedule 分组管理"""
    
    def get_by_schedule(self, schedule: str) -> list[BaseCollector]:
        """获取某个频率下的所有采集器"""
        
    def get_available(self) -> list[BaseCollector]:
        """获取所有当前可用的采集器"""
        
    def collect_all(self, schedule: str) -> list[Signal]:
        """执行某个频率的全部采集器，返回合并后的信号"""
```

---

## 六、数据流

### 核心流水线

```
Scheduler 触发
    │
    ▼
CollectorRegistry.collect_all("5min")
    │ 返回 list[Signal]
    ▼
SentimentAnalyzer.batch_analyze(signals)
    │ 填充 signal.sentiment + signal.sentiment_score
    ▼
SignalStore.save_batch(signals)
    │ 持久化到 SQLite
    ▼
EventTracker.process(signals)
    │ 聚类 → 创建/更新 Event
    ▼
TrendEngine.update(events)
    │ 计算趋势 → 更新阶段
    ▼
ConsensusEngine.update(events)
    │ 计算共识 → 更新 direction/strength/coherence
    ▼
AlertEngine.check(events)
    │ 异动检测 → 触发预警
    ▼
[可选] 推送通知 / 写入报告
```

### 定时频率

| 频率 | 执行什么 | 数据源 |
|------|---------|--------|
| 每 5 分钟 | 采集 + NLP + 入库 + 事件更新 | 财联社, 东方财富快讯, 人气榜 |
| 每 30 分钟 | 热搜采集 + 财经过滤 | 微博, 百度, 抖音, 头条 |
| 每日 09:00 | 深度采集 + 报告生成 | 研报, 小红书KOL, 雪球 |
| 实时 | 异动检测 | 基于入库后触发 |

---

## 七、关键算法

### 7.1 事件聚类（EventTracker）

```
输入：最近 N 小时的 signals
步骤：
  1. jieba 分词 → 提取名词/专有名词
  2. 计算 TF-IDF 权重
  3. 相似度矩阵：两条 signal 的关键词重合度 > 阈值(0.5) → 归为同组
  4. 每组生成/更新一个 Event
  5. 新 signal 尝试匹配已有 Event（关键词命中≥2个）
```

### 7.2 趋势计算（TrendEngine）

```
输入：某 Event 的全部 signals + 时间范围
步骤：
  1. 按小时/天分桶 → 每桶统计 {count, heat_avg, sentiment_avg, sentiment_std}
  2. MA(3) 平滑热度
  3. 斜率 = heat_ma[t] - heat_ma[t-1]
  4. 阶段判断：
     - count < baseline 且 slope > 0 → emerging（萌芽）
     - count > baseline 且 slope > 0 → fermenting（发酵）
     - heat_ma > mean + 2σ          → peak（高潮）
     - slope < 0 且 count > baseline → declining（衰退）
     - count ≈ baseline             → faded（消退）
```

### 7.3 共识度量（ConsensusEngine）

```
输入：某 Event 关联的全部 signals 的 sentiment_score[]
输出：Consensus(direction, strength, coherence)

direction = mean(sentiment_scores)                    # -100~+100
strength  = normalize(signal_count + sum(heat), 0~100) # 参与度
coherence = 1 - (std(sentiment_scores) / 50)           # 越小越分歧
```

### 7.4 异动检测（AlertEngine）

```
触发条件（满足任一）：
  - 热度突增：当期 heat > 前3期均值 × 3
  - 情绪骤变：sentiment_avg 变化 > 40 分
  - 跨平台扩散：1小时内 event 新增 3+ 平台来源
  - 共识极化：coherence 从 >0.7 突降到 <0.4（一致变分歧）
```

---

## 八、配置管理

```python
# src/config.py
@dataclass
class Config:
    # 数据库
    db_path: str = "~/.market-sentiment-tracker/sentiment.db"
    
    # 采集器凭证
    xhs_cookie: str = ""
    xhs_xs: str = ""
    xueqiu_cookie: str = ""
    futu_token: str = ""
    
    # NLP
    llm_api_key: str = ""
    llm_base_url: str = ""
    
    # 阈值
    event_similarity_threshold: float = 0.5
    alert_heat_multiplier: float = 3.0
    alert_sentiment_change: float = 40.0
    trend_ma_window: int = 3
    event_stale_hours: int = 48
    
    @classmethod
    def from_env(cls) -> "Config":
        """从环境变量加载配置"""
        ...
```

---

## 九、里程碑

| 阶段 | 交付 | 核心能力 | 依赖 |
|------|------|---------|------|
| **M1** ✅ | collectors + CLI 验证 | 手动拉取数据验证接口 | - |
| **M2** | domain + store + 采集入库 | Signal 自动入库+查询 | M1 |
| **M3** | analyzer + event_tracker | 事件自动聚类识别 | M2 |
| **M4** | trend_engine + consensus_engine | 趋势计算+共识度量 | M3 |
| **M5** | alert_engine + scheduler | 自动采集+异动预警 | M4 |
| **M6** | report + CLI 命令完善 | HTML 报告+完整交互 | M5 |
| **M7** | hot-radar 集成 + 扩散追踪 | 跨平台传播路径 | M5 |
| **M8** | 小红书KOL + 研报 | 聪明钱观点层 | M5 |

---

## 十、设计原则

1. **单向依赖**：Interface → Engine → Domain ← Store/Collectors/Analyzer。Domain 层不依赖任何外部。
2. **采集器可插拔**：新增数据源只需新增一个 `collectors/xxx.py` 实现 `BaseCollector`，注册即用。
3. **分析器可替换**：NLP 策略通过降级链组合，可随时切换 LLM/SnowNLP/关键词。
4. **存储可迁移**：Store 层接口稳定，底层从 SQLite 切 PostgreSQL 不影响上层。
5. **频率解耦**：不同数据源按各自适合的频率独立采集，不互相阻塞。
6. **渐进式构建**：每个里程碑独立可用，不需要一次性全部完成。
