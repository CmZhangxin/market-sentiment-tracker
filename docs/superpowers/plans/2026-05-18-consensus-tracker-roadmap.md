# 共识追踪系统 — 实施路线图总览

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将 `docs/superpowers/specs/2026-05-18-consensus-tracker-design.md` 中定义的 L1-L5 共识追踪系统从设计落地为可运行代码，沿 M2→M7 里程碑逐步交付。

**Architecture:** Pipeline 架构——采集(Collectors)→NLP分析(Analyzer)→入库(Store)→引擎层(EventTracker/ConsensusEngine/TrendEngine/AlertEngine/StockScreener)→接口层(CLI/HTML/Skill)。领域模型纯数据结构无 IO，引擎层编排一切。

**Tech Stack:** Python 3.11+, httpx, SQLite, click+rich (CLI), snownlp+jieba+openai (NLP), schedule (调度), jinja2 (报告)

---

## 当前状态 (M1 ✅ 已完成)

已实现：
- `src/collectors/` — 5 个采集器（CLS、东财快讯、同花顺热股、东财人气、雪球）
- `src/domain/signal.py` — Signal dataclass（基础版，symbols 为 list[str]）
- `src/store/db.py` — SQLite 建库建表（signals/events/consensus_history/alerts/watchlist）
- `src/store/signal_store.py` — signals 表 CRUD
- `src/engine/pipeline.py` — 采集→NLP→入库流水线
- `src/analyzer.py` — NLP 降级链（LLM→SnowNLP→关键词）
- `src/cli.py` — 基础 CLI（collect/events/hot/track）

---

## M2: Domain + Store 增强 — 让数据模型对齐 spec

**目标：** 领域模型、数据库 schema、Store 层完全对齐 spec § 六定义。

| # | Task | 文件 | 关键点 |
|---|------|------|--------|
| 1 | Signal 增强 | `src/domain/signal.py` | `symbols` → `dict[str,float]`；新增 `sentiment_disagreement` |
| 2 | Event 实现 | `src/domain/event.py` | 补全 dataclass：topic/keywords/stage/direction/consensus/propagation |
| 3 | Consensus 实现 | `src/domain/consensus.py` | `ConsensusLayer` + `Consensus` 完整四层结构 |
| 4 | Alert 实现 | `src/domain/alert.py` | 对齐 spec 字段 |
| 5 | DB Schema v2 | `src/store/db.py` | ALTER/重建表：signals 新增 `sentiment_disagreement`+`symbols` JSON dict；consensus_history 扩展四层字段；events 补 `propagation` |
| 6 | EventStore | `src/store/event_store.py` | events 表 CRUD |
| 7 | ConsensusStore | `src/store/consensus_store.py` | consensus_history 表 CRUD（含时序查询） |
| 8 | AlertStore | `src/store/alert_store.py` | alerts 表 CRUD |
| 9 | WatchlistStore | `src/store/watchlist_store.py` | watchlist 表 CRUD |
| 10 | Domain 单测 | `tests/test_domain/` | 每个 dataclass 的构造/序列化测试 |
| 11 | Store 单测 | `tests/test_store/` | 内存 SQLite CRUD 测试 |

**交付标准：** `pytest tests/test_domain tests/test_store -v` 全绿；Signal→Event→Consensus 可序列化到 SQLite 并读回。

---

## M3: Analyzer 增强 + EventTracker — NLP[-1,+1] + 事件聚类

**目标：** 完整 NLP 降级链 + sentiment_disagreement 计算 + 关键词/TF-IDF 事件聚类。

| # | Task | 文件 | 关键点 |
|---|------|------|--------|
| 1 | Analyzer 重构 | `src/analyzer.py` | 输出 `[-1,+1]` score + `uncertain` label；三模型并跑计算 `disagreement` |
| 2 | LLM Prompt | `src/analyzer.py` | few-shot 金融语境；方面级多股票打分；输出 JSON schema |
| 3 | EventTracker 核心 | `src/engine/event_tracker.py` | jieba 分词→TF-IDF→相似度矩阵→聚类→创建/更新 Event |
| 4 | EventTracker 匹配 | `src/engine/event_tracker.py` | 新 signal 匹配已有 Event（关键词命中≥2） |
| 5 | Pipeline 扩展 | `src/engine/pipeline.py` | 采集→NLP→入库→EventTracker.process() |
| 6 | 单测：Analyzer | `tests/test_engine/test_analyzer.py` | mock LLM/SnowNLP 验证降级+disagreement |
| 7 | 单测：EventTracker | `tests/test_engine/test_event_tracker.py` | 验证聚类合并、新事件创建、匹配已有 |

**交付标准：** `sentiment collect` 后 SQLite events 表有聚类事件；`sentiment events` 展示事件列表 + 阶段。

---

## M4: ConsensusEngine + TrendEngine — 分层共识度量 + 阶段判定

**目标：** 四层共识分层计算 + Δ量 + cross_layer_divergence + 五阶段判定。

| # | Task | 文件 | 关键点 |
|---|------|------|--------|
| 1 | ConsensusEngine 核心 | `src/engine/consensus_engine.py` | 每层 direction(credibility加权)/strength(30日百分位)/coherence(熵) |
| 2 | Δ 量计算 | `src/engine/consensus_engine.py` | 24h 前值 + direction_rank_pct（所有活跃事件百分位） |
| 3 | 层间分歧 | `src/engine/consensus_engine.py` | cross_layer_divergence + smart_money_signal 四态 |
| 4 | Temperature | `src/domain/consensus.py` | temperature 合成 0-100 |
| 5 | TrendEngine | `src/engine/trend_engine.py` | 五阶段判定（萌芽/发酵/高潮/衰退/消退）+ heating/stable/cooling |
| 6 | Pipeline 扩展 | `src/engine/pipeline.py` | EventTracker→ConsensusEngine.update()→TrendEngine.update() |
| 7 | 单测：ConsensusEngine | `tests/test_engine/test_consensus_engine.py` | 验证四层计算、熵归一化、层间分歧 |
| 8 | 单测：TrendEngine | `tests/test_engine/test_trend_engine.py` | 验证五阶段跳转逻辑 |

**交付标准：** `sentiment event "茅台"` 展示四层共识 + Δ量 + smart_money_signal + 阶段。

---

## M5: AlertEngine + AnomalyClassifier + StockScreener — 异动 + 三池

**目标：** 异动检测 + 7 种形状分类 + 三个股票池筛选（含触发链）。

| # | Task | 文件 | 关键点 |
|---|------|------|--------|
| 1 | AlertEngine | `src/engine/alert_engine.py` | 5 种触发条件（热度突增/情绪骤变/跨平台/共识极化/层间分歧） |
| 2 | AnomalyClassifier | `src/engine/anomaly_classifier.py` | 7 种形状判定（flip/v_reverse/polarize/collapse/accelerate/smart_money_divergence/stable） |
| 3 | StockScreener 核心 | `src/engine/stock_screener.py` | 三池筛选（形成池/瓦解池/稳定池）+ 排序 + limit |
| 4 | 触发链构建 | `src/engine/stock_screener.py` | 每只股票的关键 signals 列表（按 source_layer+time 分组） |
| 5 | Pipeline 扩展 | `src/engine/pipeline.py` | ConsensusEngine→AlertEngine.check()→StockScreener.generate_pools() |
| 6 | 单测：AlertEngine | `tests/test_engine/test_alert_engine.py` | 验证每种触发条件 |
| 7 | 单测：AnomalyClassifier | `tests/test_engine/test_anomaly_classifier.py` | 验证 7 种形状 |
| 8 | 单测：StockScreener | `tests/test_engine/test_stock_screener.py` | 验证三池筛选 + 触发链完整性 |

**交付标准：** `sentiment pool emerging/fading/stable` 输出三池；`sentiment alerts` 输出异动 Top 10 + 形状分类。

---

## M6: Scheduler + CLI 完善 — 定时三段采集 + 全部命令

**目标：** 三段定时调度 + CLI 全命令实现 + 完整的接口层。

| # | Task | 文件 | 关键点 |
|---|------|------|--------|
| 1 | Scheduler 核心 | `src/scheduler/jobs.py` | 三段调度（08:00盘前/11:30盘中/16:00盘后）+ schedule 库 |
| 2 | CLI: consensus | `src/cli.py` | `sentiment consensus` 共识概览（模板化输出） |
| 3 | CLI: pool | `src/cli.py` | `sentiment pool emerging/fading/stable` 三池 |
| 4 | CLI: alerts | `src/cli.py` | `sentiment alerts` 异动扫描 |
| 5 | CLI: event detail | `src/cli.py` | `sentiment event <topic>` 单事件深挖 |
| 6 | CLI: sources | `src/cli.py` | `sentiment sources` 数据源状态 |
| 7 | CLI: daemon | `src/cli.py` | `sentiment daemon` 前台运行定时调度 |
| 8 | CLI Rich 格式化 | `src/cli.py` | rich Table/Panel 美化输出，对齐 § 十七报告模板 |

**交付标准：** 全部 12 个 CLI 命令可用；`sentiment daemon` 启动后按调度时间自动采集。

---

## M7: HTML Report + Agent Skill — 日报 + 自然语言查询

**目标：** HTML 日报生成 + SKILL.md Agent Skill 响应自然语言查询。

| # | Task | 文件 | 关键点 |
|---|------|------|--------|
| 1 | 报告模板 | `src/report/templates/daily.html` | Jinja2 模板：ECharts 趋势图 + 三池 + 异动 |
| 2 | 报告生成器 | `src/report/generator.py` | 数据聚合→渲染 HTML→输出文件 |
| 3 | CLI: report | `src/cli.py` | `sentiment report` 生成并打开 HTML |
| 4 | SKILL.md 更新 | `SKILL.md` | 定义 Agent Skill 自然语言→CLI 映射 |
| 5 | Skill 处理器 | `src/skill.py` | 自然语言意图识别→调用对应引擎→格式化响应 |

**交付标准：** `sentiment report` 生成 HTML 日报可在浏览器打开；Agent Skill 能回答"茅台市场怎么看"。

---

## M8: 大众层集成 (hot-radar) — 补齐 L4

**目标：** 补齐微博/百度/抖音/头条热搜采集器 + 财经过滤。

| # | Task | 文件 | 关键点 |
|---|------|------|--------|
| 1 | 微博热搜采集器 | `src/collectors/public/weibo_hot.py` | 登录态 Cookie + 热度阈值 |
| 2 | 小红书 KOL | `src/collectors/public/xiaohongshu.py` | Cookie + 财经类目过滤 |
| 3 | 财经过滤器 | `src/collectors/public/finance_filter.py` | 关键词命中 + NLP 金融相关性判断 |
| 4 | 注册到 registry | `src/collectors/__init__.py` | schedule='all' 时采集 L4 |

**交付标准：** `sentiment collect` 能从 L4 大众层拉取数据并标注 `source_layer=public`。

---

## 里程碑依赖关系

```
M1 ✅ → M2 → M3 → M4 → M5 → M6 → M7
                                      ↘ M8 (可并行于 M6/M7)
```

## 时间估算

| 里程碑 | 预估工作量 | 核心风险 |
|--------|-----------|---------|
| M2 | 2-3h | schema 迁移需处理已有数据 |
| M3 | 4-5h | EventTracker 聚类质量需调参 |
| M4 | 4-5h | 30日百分位需足够历史数据 |
| M5 | 3-4h | 形状分类逻辑复杂，需充分单测 |
| M6 | 2-3h | CLI 格式化较机械 |
| M7 | 3-4h | HTML 模板 + ECharts 集成 |
| M8 | 2-3h | 大众层 Cookie/反爬不确定性 |

**总计约 20-27h 工作量。**

---

## 关键设计约束（执行时必须遵守）

1. **Domain 层零 IO** — dataclass 不依赖任何外部包
2. **依赖方向单向** — cli→engine→(collectors+analyzer+store)→domain
3. **symbols 为 dict[str,float]** — 一篇新闻对不同股票相关度不同
4. **stage 用中文** — 萌芽/发酵/高潮/衰退/消退（CLI 别名用英文 emerging/fading/stable）
5. **Δ 量为一等公民** — 所有指标必须同时输出当前值+24h前值+变化排名百分位
6. **触发链必填** — 进入任何股票池的标的必须有完整因果链路
7. **异动+稳定盘同时呈现** — 避免认知偏差
8. **NLP disagreement** — 异动检测命中时回头补跑三模型计算 disagreement
9. **报告模板锁定** — CLI 输出必须按 § 十七 模板，不允许自由发挥
