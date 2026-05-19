# 财经热点趋势追踪系统 — 全量设计文档

## 一、产品定位

**一句话**：个人投资者的市场共识扫描工具——把 A 股全网的新闻/讨论/榜单/研报聚合成结构化的共识视图，让用户在「完整证据链」之上自主做投资判断。

**核心价值**：**信息整合 + 证据链 + 系统发现的提示**，不替用户做决策。

**目标用户**：个人投资者（懂金融的中等水平及以上），CLI + Agent Skill + HTML Report 三形态。

**设计原则**：
- **工具，不是产品**：给信息和事实，不给"建议买/卖"。
- **黑盒越少越好**：所有结论必须能追溯到原始信号。
- **可被替代的规则不放进核心**：单一筛选规则放在"快捷视图"层，可随时调整，不影响主线信息层。

---

## 二、最终输出

### 2.1 主线产出：L1-L5 信息层（事件维度）

参考 `docs/DATA_SOURCES.md` 定义的五层问题，对**每个活跃事件**输出一份结构化视图：

| 层 | 问题 | 输出 | 数据来源模块 |
|---|------|------|----------|
| **L1** | 现在市场在聊什么 | 事件列表（去重聚类后） | 模块 A：财联社 + 东财快讯 + 热搜过滤 |
| **L2** | 市场什么态度 | 共识方向（看涨/看跌/分歧） | 模块 B：新闻 NLP + 雪球社区情绪 |
| **L3** | 共识有多强 | 共识强度（参与度 + 一致性） | 模块 B：人气榜 + 雪球选股器 + 热搜 |
| **L4** | 共识在变强还是变弱 | 趋势阶段（萌芽/发酵/高潮/衰退/消退） | 模块 C：人气榜时序 + 信号密度 + 情绪变化 |
| **L5** | 聪明钱怎么看 | KOL/机构观点列表 | 模块 D：研报 + 小红书 KOL + 知乎 + 36kr |

**附加维度**（贯穿全局）：
- **扩散链**（模块 E）：事件经过哪些平台、各平台首次出现时间，判断处于"专业圈→投资者→大众"的哪个阶段
- **层间观察**：机构层与散户层的方向差异（背离时作为反向参考）
- **变化量（Δ）**：所有指标同时输出当前值 + 24h 前值 + 变化排名百分位

### 2.2 系统发现的提示（事实层，非建议）

在 L1-L5 信息之上，系统主动标注**值得关注的事实**——但不下结论。例如：

```
⚠️ coherence 24h 内从 0.78 → 0.32（异动阈值 0.2）
⚠️ 机构层 +0.6 / 散户层 -0.5（背离 1.1，阈值 0.8）
⚠️ 已扩散到 L4 大众层（往往是 peak 信号）
```

提示是**事实陈述 + 阈值标注**，把"该不该买"的判断完全留给用户。

### 2.3 快捷视图（副产品）：三池速览

当用户问"今天值得关注的标的有哪些"时，系统从 L1-L5 视图中筛出三个**快捷列表**：

| 快捷池 | 来源 | 用途 |
|--------|------|------|
| 共识形成池 | L4 阶段 ∈ {萌芽, 发酵} + L3 强度上升 + L2 方向逐渐统一 | 新机会扫描 |
| 共识瓦解池 | L4 阶段 ∈ {衰退, 消退} + 一致性下降 | 风险扫描 |
| 稳定共识盘 | 长期高强度 + 高一致性 + 无异动 | 市场锚点（认知参照） |

**重要约束**：
- 三池**只是 L1-L5 的衍生筛选**，不是核心产出
- 进入快捷池的每只股票，**必须能展开到完整的 L1-L5 事件视图**（含证据链）
- 筛选规则**可调整、可关闭**，不影响主线信息层

---



## 三、理论推演

> 主线产出是 L1-L5 信息层（参见 § 二）。本节自顶向下论证：从五层问题出发，每一步推演出系统需要什么基础设施。所有术语对齐 `docs/DATA_SOURCES.md` 与 `docs/ARCHITECTURE.md`。

### 3.0 推演全景图

```
                  ┌────────────────────────────────────────┐
                  │  目标：L1-L5 信息层 + 证据链 + 系统提示    │
                  │  快捷副产出：三池视图                     │
                  └────────────────┬───────────────────────┘
                                   │ 反推
                                   ▼
        ╔═══════════════════════════════════════════════════╗
        ║       Part A：先解决"信息从哪里来"                  ║
        ╚═══════════════════════════════════════════════════╝
                                   │
        3.1 L1-L5 各需要什么数据？  → 模块 A/B/C/D/E 分工
                                   │
        3.2 跨模块的统一格式？      → Signal 标准化
                                   │
        3.3 信号如何变成事件？      → 事件聚类（仅 L1 来源数据）
                                   │
        ╔═══════════════════════════════════════════════════╗
        ║       Part B：从事件计算 L2-L4                      ║
        ╚═══════════════════════════════════════════════════╝
                                   │
        3.4 事件的 L2 共识方向？    → NLP 情绪 + credibility 加权
                                   │
        3.5 事件的 L3 共识强度？    → 参与度 + 一致性两维
                                   │
        3.6 事件的 L4 趋势阶段？    → 五阶段（萌芽/发酵/高潮/衰退/消退）
                                   │
        ╔═══════════════════════════════════════════════════╗
        ║       Part C：附加维度（贯穿全局）                  ║
        ╚═══════════════════════════════════════════════════╝
                                   │
        3.7 L5 聪明钱怎么呈现？     → 独立列表，不进 NLP 池
                                   │
        3.8 事件扩散链怎么追踪？    → propagation 字段
                                   │
        3.9 系统提示从哪来？        → 异动事实陈述
                                   │
        3.10 三池快捷视图如何衍生？ → L1-L5 之上的筛选副产品
                                   │
                                   ▼
                    ┌────────────────────────────────┐
                    │  闭环：10 个决策共同支撑产出      │
                    └────────────────────────────────┘
```

**推演原则**：
- 严格遵守 § 一设计原则——**给信息和事实，不替用户决策**
- 每一步只回答"需要什么 + 怎么算"，不引入未经需求文档验证的概念
- 所有阈值标注为"初始经验值"，等待回测校准

---

### 3.1 L1-L5 各需要什么数据？—— 模块 A/B/C/D/E 分工

`DATA_SOURCES.md` 已经把数据源按**价值角色**分成五个模块。每个模块对应一个或多个 L 层问题：

| 模块 | 解决的 L 层 | 主力数据源 | 处理逻辑 |
|------|-----------|----------|---------|
| **A 热点发现** | L1 | 财联社 + 东财快讯 + 微博/百度/头条热搜（财经过滤） | 提取关键词 → 聚类成事件 |
| **B 共识度量** | L2 + L3 | 人气榜 + 雪球选股器 + 财联社/东财 NLP + 雪球社区 + 抖音 | 方向打分 + 强度归一化 |
| **C 趋势追踪** | L4 | 人气榜时序 + 财联社信号密度 + 微博热搜上榜 + 情绪均值变化 | 时序聚合 → 阶段判定 |
| **D 聪明钱** | L5 | 东财研报 + 小红书 KOL + 知乎 + 36kr | 独立列表呈现，不进 NLP 池 |
| **E 扩散追踪** | 附加 | 全部模块的数据按出现时间编排 | 记录"专业 → 投资者 → 知识 → 大众"四阶段时间戳 |

**关键认知**：
- **同一个数据源可属于多个模块**——人气榜既在 B（强度度量）又在 C（趋势时序）。模块不是数据源的归属分类，是数据源的**功能视角**
- **L5 独立处理**——研报和 KOL 是"领先指标"，不参与 NLP 共识池的合成，单独呈现给用户判断

---

### 3.2 跨模块的统一格式 —— Signal 标准化

各模块来的数据格式千差万别（财联社是 JSON 快讯、人气榜是排名表、研报是 PDF、热搜是榜单字符串）。要在上层统一处理，必须先**标准化为同一种数据结构**。

**Signal**：所有数据源采集后转换的标准化单元。

```python
@dataclass
class Signal:
    id: str                  # "{source_key}:{原始id}"
    source: str              # 财联社/东财快讯/人气榜/...
    source_type: str         # news / rank / hot_search / kol / report
    market: str              # cn / hk
    title: str
    content: str | None
    published_at: datetime
    sentiment_score: float | None    # -1 ~ +1（NLP 标注后填充，按需）
    symbols: list[str]               # 关联股票代码
    heat: int                        # 热度值（讨论量/排名分/热搜值）
    url: str | None
```

**论证**：
- 这是"最小公共集"——所有数据源都能填出来
- `sentiment_score` 是可选的（人气榜/榜单没有情绪可标）
- `heat` 是数据源自带的"权重"——榜单是排名分、新闻是阅读量、社交帖是互动量
- 不在 Signal 里加 source_layer / credibility 等推测性字段——这些是模块层加工后的派生量，不属于"采集原始数据"

---

### 3.3 信号如何变成事件 —— 聚类（仅 L1 模块 A 来源）

L1 的核心产出是"事件列表"。事件**不是采集来的，是从信号聚类算出来的**。

**聚类只用模块 A 的数据**（财联社 + 东财快讯 + 财经过滤后的热搜），原因：

| 模块 | 能否做事件发现 | 原因 |
|------|--------------|------|
| **A 热点发现** ✅ | 文本干净、时间早、是事件**首次客观陈述** |
| B 共识度量 | 人气榜/选股器是**结果**，没有事件语义；雪球评论已经在讨论某事件，不是首发 |
| C 趋势追踪 | 是 B 的时序版本，同理 |
| D 聪明钱 | 研报/KOL 是**对事件的解读**，滞后 |
| E 扩散追踪 | 是后续判断，不是来源 |

**聚类规则**：

```
1. jieba 分词 → 提取名词/专有名词
2. TF-IDF 计算关键词权重
3. 关键词重合度 > 阈值（初始 0.5）→ 归为同 Event
4. 时间窗：48h 内（初始）；超过则视为新事件（如"年内第四次调价"）
5. 后续来的信号：关键词命中 ≥ 2 个匹配已有 Event
```

**Event 数据结构**（对齐 `ARCHITECTURE.md`）：

```python
@dataclass
class Event:
    id: str
    topic: str                          # "茅台年内第三次调价"
    keywords: list[str]
    stage: str                          # 萌芽/发酵/高潮/衰退/消退（见 3.6）
    consensus: Consensus                # 方向/强度/一致性（见 3.4/3.5）
    first_seen: datetime
    peak_time: datetime | None
    last_signal_at: datetime
    signal_count: int
    platforms: list[str]                # 已出现的平台
    propagation: dict[str, datetime]    # 平台 → 首次出现时间（见 3.8）
```

**关键约束**：
- 模块 B/C/D/E 的信号**不创建新事件**——它们通过 `symbols` 字段或关键词匹配，**关联到已有事件**
- 没有 L1 信号触发的事件 = 不存在的事件（避免噪声造池）

---

### 3.4 事件的 L2 共识方向 —— NLP 情绪 + credibility 加权

L2 回答"市场对该事件的态度"，输出 -1 ~ +1 的 direction。

**两个子问题**：

**3.4.1 单条信号的情绪怎么打？**

`sentiment_score ∈ [-1, +1]` 连续值，由 NLP 降级链产出：

```
LLM（gpt-4o-mini / DeepSeek） 优先
  ↓ 不可用降级
SnowNLP（中文情绪 0~1 映射到 -1~+1 + 金融词典 boost）
  ↓ 不可用降级
关键词匹配（看涨/看跌词表）
```

**3.4.2 多条信号怎么合成 event 的 direction？**

不是简单求平均——不同数据源的"一票"价值不同。每条 Signal 在合成 direction 时**带 credibility 权重**：

```
direction = Σ(score[i] × credibility[i]) / Σ(credibility[i])
```

`credibility` 是模块层的派生量（不在 Signal 自身），由数据源决定：

| 数据源类别 | credibility 初始值 | 理由 |
|----------|-----------------|------|
| 研报（D） | 1.0 | 专业判断、有可追责署名 |
| 财联社/东财快讯（A） | 0.9 | 客观陈述、有编辑把关 |
| 雪球社区（B） | 0.7 | 反映真实观点但含主观 |
| 热搜情绪推断（A 大众） | 0.5 | 高噪声、易传染 |

**注**：credibility 是**初始经验值**，回测校准。

---

### 3.5 事件的 L3 共识强度 —— 参与度 + 一致性两维

L3 回答"共识有多强"。`DATA_SOURCES.md` 已经给出两个指标：

- **共识强度（strength）**：标准化（人气排名 + 热搜排名 + 换手率），反映"多少人在参与"
- **共识一致性（coherence）**：1 - std(情绪) / 100，反映"参与者意见多统一"

为什么需要这两个维度，而不只是一个？

**反例 1**：A 事件 direction=+0.5（100 人参与），B 事件 direction=+0.5（3 人参与）——同样看涨，A 更值得关注 → 需要 strength。

**反例 2**：A 事件 direction=+0.5（80% 看涨 + 20% 中性），B 事件 direction=+0.5（50% 看涨 + 50% 看跌互相抵消）——同样均值，B 是高分歧伪共识 → 需要 coherence。

**数学定义**（对齐 ARCHITECTURE.md § 7.3，并优化为自适应版本）：

```
strength  = percentile_rank(signal_count + sum(heat), 30day_history) × 100
            范围 [0, 100]：30 日百分位排名，自适应标准化

coherence = 1 - H / log(3)
            H = -Σ p[i] × log(p[i])，p_bull / p_bear / p_neutral 三分类
            范围 [0, 1]：1 = 完全一致，0 = 完全分歧
```

**论证**：
- strength 用百分位排名而非绝对值——自适应，不受接入新数据源时 signal_count 突增影响
- coherence 用熵而非方差——sentiment 已经是三分类概率分布，熵是信息论上的自然度量

---

### 3.6 事件的 L4 趋势阶段 —— 五阶段

L4 回答"共识在变强还是变弱"。事件演化是连续的，但**离散化为有限阶段**便于人理解和后续筛选。

**对齐 `DATA_SOURCES.md` 已定义的五阶段**：

| stage | 判定条件（对齐 DATA_SOURCES + 量化） | 含义 |
|-------|----------------------------------|------|
| **萌芽期** | signal_count < baseline，仅 L3 媒体出现，人气榜未上榜 | 事件刚发生，未扩散 |
| **发酵期** | signal_count > baseline 且 slope > 0，人气榜进入 Top 50 | 投资者开始关注，共识在形成 |
| **高潮期** | heat_ma > mean + 2σ，微博热搜上榜或人气榜 Top 10 | 已扩散到大众，可能接近顶部 |
| **衰退期** | slope < 0 且 count 仍 > baseline | 热度下降但事件未消化完 |
| **消退期** | count ≈ baseline，热搜下榜 | 回归基线，事件消化完毕 |

**趋势计算算法**（对齐 ARCHITECTURE.md § 7.2）：

```
1. 按小时分桶 → 每桶 {count, heat_avg, sentiment_avg, sentiment_std}
2. MA(3) 平滑热度
3. 斜率 = heat_ma[t] - heat_ma[t-1]
4. 按上表判定 stage
```

**对应的投资语义**（不下结论，仅提示）：
- 萌芽期 → 信息密度低，可能是布局窗口
- 发酵期 → 共识正在形成，建仓候选
- 高潮期 → 利好/利空可能出尽，注意拐点
- 衰退期 → 事件影响减弱，根据 direction 看反转或继续
- 消退期 → 回归基本面交易，事件维度退出

---

### 3.7 L5 聪明钱怎么呈现 —— 独立列表，不进 NLP 池

研报和 KOL 是**领先指标**：

- 研报：券商专业判断，往往领先于散户情绪
- KOL（小红书但斌/段永平、知乎大 V）：声誉投资者的仓位变动

**关键决策：L5 数据不参与 L2 direction 的合成，作为独立维度呈现**。

理由：
- 研报评级"买入/增持/减持"是**离散判断**，与文本 NLP 情绪打分不在同一量纲
- KOL 一条帖子的影响力 ≠ 财联社一条快讯——强行加权会扭曲 direction
- 用户看 L5 时关心的是"谁说了什么"，不是合成后的一个分数

**呈现方式**：每个 Event 视图里独立列出关联的 D 模块信号：

```
[L5 聪明钱]
  研报:
    - [中航证券] 维持买入，目标价 XXX
    - [广发] 上调评级，从中性到买入
  KOL:
    - [小红书] 但斌仓位 94%（赞 858）
    - [知乎] 热门回答深度分析（赞 2.3k）
```

让用户**自己判断"机构看好 vs 散户情绪"是否背离**——而不是系统给出 smart_money_signal 这种黑盒结论。

---

### 3.8 事件扩散链怎么追踪 —— propagation 字段

`DATA_SOURCES.md` 模块 E 定义了扩散四阶段：

| 阶段 | 平台 | 含义 |
|-----|------|------|
| 1. 专业信号 | 财联社 / 东财快讯 | 业内知道 |
| 2. 投资者讨论 | 人气榜 / 雪球 | 投资者关注 |
| 3. 知识传播 | 知乎 / 36kr / 小红书 KOL | 深度分析出现 |
| 4. 大众扩散 | 微博 / 百度 / 抖音 / 头条 | 大众都在聊 |

**实现**：Event 自带 `propagation: dict[platform → first_seen_time]` 字段，每次新信号关联到事件时：

```python
if signal.source not in event.propagation:
    event.propagation[signal.source] = signal.published_at
```

**呈现**：

```
[扩散链]
  00:30 [阶段1] 财联社首发
  09:00 [阶段2] 人气榜上升
  11:00 [阶段2] 雪球热议
  14:00 [阶段4] 微博热搜上榜    ← 已扩散到大众层
```

**投资语义**（事实陈述）：
- 仅在阶段 1-2 → 共识尚未形成
- 进入阶段 3 → 共识在形成
- 进入阶段 4 → 共识已充分形成，可能接近尾声

---

### 3.9 系统提示从哪来 —— 异动事实陈述

在 L1-L5 信息之上，系统主动标注**值得关注的事实**，但不下结论。

**触发条件（来自 ARCHITECTURE.md § 7.4，对齐五层观察）**：

| 触发条件 | 阈值（初始） | 标注内容 |
|---------|------------|---------|
| 热度突增 | heat > 前 3 期均值 × 3 | "⚠️ 热度突增 X 倍" |
| 情绪骤变 | direction 变化 > 0.4 | "⚠️ 情绪 24h 内从 X 翻转到 Y" |
| 共识极化 | coherence 从 >0.7 突降至 <0.4 | "⚠️ coherence 跳水 X→Y" |
| 跨平台扩散 | 1h 内新增 ≥3 平台 | "⚠️ 1h 内扩散到 N 个平台" |
| 进入高潮期 | stage 转换为高潮 | "⚠️ 已扩散到大众层（peak 信号）" |

**输出形式（强调"事实"而非"建议"）**：

```
⚠️ coherence 24h 内从 0.78 → 0.32（异动阈值 0.2）
⚠️ heat 当期 1200，前 3 期均值 280（4.3 倍，阈值 3）
⚠️ 已扩散到 L4 大众层（往往是 peak 信号）

[关联证据]
- 09:30 财联社：茅台调价
- 11:00 雪球热门：分歧加大（前 24h coherence 0.78）
- 14:00 微博热搜上榜
```

**关键约束**：提示**永远不写**"建议买入/卖出/减仓"——只写事实和阈值，判断留给用户。

---

### 3.10 三池快捷视图如何衍生 —— 副产品

当用户问"今天值得关注的标的有哪些"时，从 L1-L5 视图中筛选出三个快捷列表。

**这是 L1-L5 之上的查询，不是核心产出**。规则可调、可关闭、可扩展。

| 池 | 筛选规则（初始版本） | 排序 | 含义 |
|---|------------------|-----|------|
| 共识形成池 | stage ∈ {萌芽, 发酵} + L3 strength 上升 + L2 direction 逐渐统一 | strength 24h Δ DESC | 新机会扫描 |
| 共识瓦解池 | stage ∈ {衰退, 消退} + coherence 下降 | coherence 24h Δ DESC | 风险扫描 |
| 稳定共识盘 | strength > 70 分位 + coherence > 0.7 + 无异动提示 | strength DESC | 市场锚点 |

**强约束**：
- 每只股票必须**附完整 L1-L5 事件视图链接**（点开能看到证据）
- 不带证据链的快捷池条目 = 死数据，不输出
- **三池规则版本号化**，便于回测验证哪一版规则更有效

---

### 3.11 已锁定的决策（后续设计基于此）

| # | 决策 | 影响的下游设计 |
|---|------|--------------|
| TD-1 | 主线产出 = L1-L5 信息层 + 证据链 + 系统提示 | § 二最终输出、§ 十一接口层、§ 十七报告模板 |
| TD-2 | 五个数据源模块 A/B/C/D/E（按价值角色） | § 九数据源配置、Collectors 注册分组 |
| TD-3 | Signal 标准化作为跨模块统一格式 | § 六领域模型、§ 五采集器接口 |
| TD-4 | 事件聚类仅用模块 A 数据 | EventTracker 输入约束、Event.platforms 起点 |
| TD-5 | sentiment_score ∈ [-1, +1] 连续值 + NLP 降级链 | § 八 NLP 章节 |
| TD-6 | direction 用 credibility 加权合成 | ConsensusEngine 实现 |
| TD-7 | strength 用 30 日百分位、coherence 用三分类熵 | § 七 7.3 共识度量 |
| TD-8 | L4 五阶段（萌芽/发酵/高潮/衰退/消退）+ 量化阈值 | TrendEngine 判定规则 |
| TD-9 | L5 聪明钱独立呈现，不进 NLP 池 | Event 视图渲染、不合成 smart_money_signal |
| TD-10 | propagation 字段追踪扩散四阶段 | Event 数据结构、扩散链渲染 |
| TD-11 | 系统提示只陈述事实 + 阈值，不给建议 | AlertEngine 输出格式 |
| TD-12 | 三池作为副产品，规则版本化 | StockScreener 实现位置、可关闭开关 |

---

### 3.12 待回测校准的参数清单

理论推演中所有数值都是**初始经验值**，必须回测校准。

| 参数 | 初始值 | 验证目标 |
|------|-------|---------|
| 关键词重合度阈值 | 0.5 | 同事件被正确合并的 F1 |
| 事件时间窗 | 48h | 事件半衰期分布 |
| credibility 各源初始值 | 见 3.4 | direction 与未来 5/10/20 日收益的 IC |
| coherence bull/bear 阈值 | ±0.2 | 三分类样本分布合理性 |
| strength 百分位窗口 | 30 天 | 自适应有效性 |
| 五阶段判定阈值 | 见 3.6 | 阶段切换与股价行为的对应关系 |
| 异动检测五条阈值 | 见 3.9 | 异动后股价/讨论量的统计 |
| 三池快捷视图筛选规则 | 见 3.10 | 各池标的胜率（版本对比） |

**回测核心问题**：

- **Q1** L2 direction 与未来 5 日股价收益的 IC 是否显著？
- **Q2** L3 coherence 高的事件，关联标的的波动率是否显著低于 coherence 低的？
- **Q3** L4 stage 从"萌芽"切到"发酵"后，关联标的的 5 日超额收益是否显著为正？
- **Q4** L4 从"高潮"切到"衰退"后，关联标的的 5 日收益是否显著为负？
- **Q5** 三池快捷视图（不同版本规则）的胜率排序是否稳定？

Q1-Q4 是核心信息层的有效性验证；Q5 是副产品规则的迭代依据。

---

## 四、系统架构（遵循 ARCHITECTURE.md 四层设计）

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
│                                                                        │
│                          StockScreener（新增：股票池筛选）              │
└──────────────────────────────┬────────────────────────────────────────┘
                               │
┌──────────────────────────────┴────────────────────────────────────────┐
│                         Domain Layer                                    │
│                                                                        │
│   Signal    Event    TrendPoint    Consensus    Alert    Watchlist    │
└──────────────────────────────┬────────────────────────────────────────┘
                               │
┌──────────────────────────────┴────────────────────────────────────────┐
│                         Infrastructure Layer                            │
│                                                                        │
│   Collectors        Analyzer        Store          Scheduler           │
└───────────────────────────────────────────────────────────────────────┘
```

**新增模块**：`StockScreener`——基于 Consensus + Stage + AnomalyPattern 产出三个股票池（快捷视图副产品）。主线 L1-L5 视图由 Interface 层直接从 Engine 层查询渲染。

---

## 五、代码结构

```
market-sentiment-tracker/
│
├── docs/
│   ├── ARCHITECTURE.md              ← 架构设计文档
│   └── DATA_SOURCES.md              ← 数据源价值梳理
│
├── src/
│   ├── __init__.py
│   │
│   ├── domain/                      ← 领域模型（纯数据结构，无依赖）
│   │   ├── __init__.py
│   │   ├── signal.py                ← Signal dataclass
│   │   ├── event.py                 ← Event dataclass
│   │   ├── consensus.py             ← Consensus, ConsensusLayer dataclass
│   │   └── alert.py                 ← Alert dataclass
│   │
│   ├── collectors/                  ← 数据采集器（按信息层级分目录）
│   │   ├── __init__.py              ← CollectorRegistry 注册中心
│   │   ├── base.py                  ← BaseCollector 抽象接口
│   │   │
│   │   ├── institutional/           ← L1 机构研判层
│   │   │   ├── __init__.py
│   │   │   ├── eastmoney_report.py  ← 东方财富研报（评级/目标价）
│   │   │   ├── northbound_flow.py   ← 北向资金十大活跃股（净买卖）
│   │   │   ├── lhb_institution.py   ← 龙虎榜机构席位（净买卖）
│   │   │   └── margin_trading.py    ← 融资融券余额变动（杠杆方向）
│   │   │
│   │   ├── trader/                  ← L2 活跃交易者层
│   │   │   ├── __init__.py
│   │   │   ├── tonghuashun_hot.py   ← 同花顺热股榜（热度/概念/连板）
│   │   │   ├── eastmoney_rank.py    ← 东方财富人气榜（排名）
│   │   │   ├── xueqiu.py           ← 雪球社区（需Cookie）
│   │   │   └── futu.py             ← 富途牛牛（需Token）
│   │   │
│   │   ├── media/                   ← L3 财经媒体层
│   │   │   ├── __init__.py
│   │   │   ├── cls.py              ← 财联社电报
│   │   │   ├── eastmoney_news.py   ← 东方财富快讯
│   │   │   └── sina724.py          ← 新浪财经7x24
│   │   │
│   │   └── public/                  ← L4 大众舆论层
│   │       ├── __init__.py
│   │       ├── weibo_hot.py         ← 微博热搜（需登录态）
│   │       └── xiaohongshu.py       ← 小红书KOL（需Cookie）
│   │
│   ├── analyzer.py                  ← NLP 情绪分析（LLM/SnowNLP/关键词 降级链）
│   │
│   ├── engine/                      ← 应用引擎（编排采集+分析+存储）
│   │   ├── __init__.py
│   │   ├── pipeline.py              ← 采集流水线：采集→NLP→入库
│   │   ├── event_tracker.py         ← 事件追踪：信号→聚类→事件→更新生命周期
│   │   ├── trend_engine.py          ← 趋势引擎：事件→时序聚合→阶段判断
│   │   ├── consensus_engine.py      ← 共识引擎：方向+强度+一致性 四层度量
│   │   ├── alert_engine.py          ← 预警引擎：热度突增/情绪骤变/跨平台扩散
│   │   └── stock_screener.py        ← 股票池筛选：共识形成池 + 共识瓦解池
│   │
│   ├── store/                       ← 持久化层（SQLite）
│   │   ├── __init__.py
│   │   ├── db.py                    ← 数据库连接+建表
│   │   ├── signal_store.py          ← signals 表 CRUD
│   │   ├── event_store.py           ← events 表 CRUD
│   │   ├── consensus_store.py       ← consensus_history 表 CRUD
│   │   ├── alert_store.py           ← alerts 表 CRUD
│   │   └── watchlist_store.py       ← watchlist 表 CRUD
│   │
│   ├── scheduler/                   ← 定时调度
│   │   ├── __init__.py
│   │   └── jobs.py                  ← 三段定时任务（盘前/盘中/盘后）
│   │
│   └── cli.py                       ← CLI 入口（click + rich）
│
├── tests/
│   ├── test_domain/                 ← 领域模型单测
│   ├── test_store/                  ← Store 层单测
│   └── test_engine/                 ← 引擎集成测试
│
├── SKILL.md                         ← Agent Skill 定义
├── _meta.json                       ← Skill 元数据
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

### 数据源四层分类（按信息生产者）

| 层级 | 目录 | 定义 | 代表什么共识 | 信号特征 |
|------|------|------|-------------|---------|
| **L1 机构研判** | `institutional/` | 券商研报、评级变动 | 专业分析师的基本面判断 | 滞后但权威，方向性强 |
| **L2 活跃交易者** | `trader/` | 热股榜、人气榜、投资社区 | 有经验投资者的短期观点 | 噪音中等，贴近盘面 |
| **L3 财经媒体** | `media/` | 快讯、7x24直播 | 信息中介的事件传播 | 高频、客观陈述为主 |
| **L4 大众舆论** | `public/` | 热搜、社交平台 | 散户/普通人的情绪反应 | 滞后但量大，极端时反向 |

### 模块职责边界

| 目录 | 职责 | 依赖方向 |
|------|------|---------|
| `domain/` | 纯数据结构定义，无 IO | 无外部依赖 |
| `collectors/` | 从外部拉取数据，标准化为 Signal | httpx → 外部API |
| `analyzer.py` | NLP 情绪分析 | snownlp, jieba, openai |
| `store/` | SQLite CRUD | sqlite3 |
| `engine/` | 编排 collector+analyzer+store，产出 domain 对象 | 依赖上述三层 |
| `scheduler/` | 定时触发 engine | schedule 库 |
| `cli.py` | CLI 命令，参数解析+格式化输出 | 依赖 engine |

### 依赖关系（单向）

```
cli.py → engine/ → domain/
                 → collectors/
                 → analyzer.py
                 → store/
```

Domain 层不依赖任何外部模块，可独立单测。

---

## 六、领域模型（基于架构文档 + 增强）

### Signal（增强：四层 source_layer + credibility + 相关度 + NLP分歧）

```python
@dataclass
class Signal:
    id: str
    source: str              # 财联社 / 东方财富 / 同花顺 / 微博热搜 ...
    source_type: str         # news / rank / hot_search / kol / report
    source_layer: str        # ← 四层："institutional" / "trader" / "media" / "public"
    credibility: float       # ← 来源可信度权重 0~1
    market: str              # cn / hk
    title: str
    content: str | None
    published_at: datetime
    sentiment_score: float | None       # ← -1 ~ +1（LLM连续分数）
    sentiment_label: str | None         # bullish / bearish / neutral / uncertain
    sentiment_disagreement: float | None # ← 新增：NLP模型间打分标准差 0~1
    symbols: dict[str, float]            # ← 改为 dict：symbol → relevance 0~1
    heat: int
    url: str | None
```

**增强说明**：
- `source_layer` 四层分类（按信息生产者）：`institutional`(机构) → `trader`(活跃交易者) → `media`(财经媒体) → `public`(大众舆论)
- `credibility`：来源可信度权重，影响共识方向的加权计算
- `sentiment_score` 范围改为 [-1, +1]：LLMQuant 实证连续分数优于宽范围离散值
- `sentiment_label` 新增 `uncertain`：允许不确定输出，避免假信号（夏普从 1.42→2.43）
- **`sentiment_disagreement`（新增）**：LLM + SnowNLP + 关键词三个打分的标准差。值越大 = 文本本身越模糊（双向消息/政策不确定性），自身就是分歧信号。理论根基：Bryzgalova et al. (NBER 2023) "Machine Forecast Disagreement"——异质模型预测标准差作为分歧度量，控制 FF5 后仍显著产生 alpha。
- **`symbols` 改为 dict**：同一条新闻对不同股票的相关度不同，必须建模。值参考 RavenPack News Analytics 工业实践，由 NER + 文本距离计算。

### Event（保持原设计）

```python
@dataclass
class Event:
    id: str
    topic: str                  # "茅台年内第三次调价"
    keywords: list[str]         # ["茅台", "调价", "涨价"]
    stage: str                  # 萌芽 / 发酵 / 高潮 / 衰退 / 消退（对齐 DATA_SOURCES.md）
    direction: str              # heating / stable / cooling
    consensus: Consensus
    first_seen: datetime
    peak_time: datetime | None
    last_signal_at: datetime
    signal_count: int
    platforms: list[str]
    propagation: dict[str, datetime]  # 平台→首次出现时间
```

### Consensus（增强：四层分层 + 共识熵 + Δ量 + 层间分歧）

```python
@dataclass
class ConsensusLayer:
    """单层共识度量（当前 + 变化量）"""
    # 水平量
    direction: float            # -1~+1 加权均值（credibility 加权）
    strength: float             # 0~100 信号量的30日百分位排名
    coherence: float            # 0~1 共识熵归一化（1=完全一致）
    # Δ 量（变化优先于水平 — 设计哲学铁律 #1）
    direction_24h: float        # 24h 前的 direction
    strength_24h: float
    coherence_24h: float
    direction_rank_pct: float   # 变化幅度在所有活跃事件中的百分位 0~1

@dataclass
class Consensus:
    institutional: ConsensusLayer   # L1 机构研判层共识
    trader: ConsensusLayer          # L2 活跃交易者层共识
    media: ConsensusLayer           # L3 财经媒体层共识
    public: ConsensusLayer          # L4 大众舆论层共识
    overall_direction: float        # 综合方向（加权，后续回测校准）
    overall_strength: float         # 综合强度
    overall_coherence: float        # 综合一致性
    anomaly_pattern: str | None     # ← 新增：异动形状分类（见下方 § 7.6）

    # 注：stage 字段在 Event 上（生命周期由事件维度管理），Consensus 只承载共识度量本身

    # 层间分歧（设计哲学铁律 #2 的直接产物）
    cross_layer_divergence: float   # 0~2，max|direction_i - direction_j|
    smart_money_signal: str         # converge / pro_bull_pub_bear / pro_bear_pub_bull / mixed

    @property
    def label(self) -> str:
        if self.overall_coherence < 0.4:
            return "高度分歧"
        if self.overall_direction > 0.3:
            return "看涨共识"
        if self.overall_direction < -0.3:
            return "看跌共识"
        return "中性/弱共识"

    @property
    def temperature(self) -> int:
        """单一温度计 0~100，用于快速判断（合成自三维 + Δ）"""
        ...
```

**增强说明（按重要性排序）**：

1. **Δ 量为一等公民**：每个层级同时输出当前值 + 24h 前值 + 变化排名百分位。用户的注意力跟着 `direction_rank_pct` 走——回答"我该最先关注哪个事件"。理论根基：Tetlock (2007)、Diether et al. (2002) 均证明变化量比水平量预测力强 2-3 倍。

2. **`cross_layer_divergence` —— 你最值钱的独家信号**：
   - 计算：`max(|direction_inst - direction_pub|, |direction_inst - direction_trader|, ...)`
   - 含义：机构看好 + 散户看空（或反之）= 强反向交易点
   - 理论根基：Da, Engelberg & Gao (2011) 证明 institutional 和 public 注意力几乎不相关。OKX 等加密类工具**完全没有这个能力**（它们只有单一聚合源）。
   - `smart_money_signal` 四态：
     - `converge` — 各层一致（共识稳固）
     - `pro_bull_pub_bear` — 机构看好散户看空 → **底部信号**
     - `pro_bear_pub_bull` — 机构看跌散户看涨 → **顶部信号**（散户接盘）
     - `mixed` — 媒体/交易者层介于两者，无定论

3. **`anomaly_pattern` 形状分类**：详见 § 7.6。Stage 是单事件纵向生命周期，anomaly_pattern 是横向异动模式分类——前者描述"现在在哪"，后者描述"该怎么操作"。

4. **`temperature` 合成指标**：三维（方向/强度/一致性）认知负担重，合成单一 0-100 指标用于报告头部。参考 SentimenTrader / 美林牛熊指标的工业实践。

5. **共识熵**：`H = -Σ(pⱼ·log pⱼ)`，归一化为 `coherence = 1 - H/log(3)`（三分类 bull/bear/neutral 的最大熵为 log(3)）。

6. **30 日百分位排名**：strength 自适应标准化，不受量纲和数据源数量变化影响。

### Alert（保持原设计）

```python
@dataclass
class Alert:
    id: str
    event_id: str
    alert_type: str         # heat_surge / sentiment_shift / cross_platform / consensus_polarize
    severity: str           # high / medium / low
    message: str
    triggered_at: datetime
    data: dict              # 触发时的具体数值
```

---

## 七、关键算法

### 7.1 事件聚类（EventTracker）— 保持架构文档设计

```
输入：最近 N 小时的 signals
步骤：
  1. jieba 分词 → 提取名词/专有名词
  2. 计算 TF-IDF 权重
  3. 相似度矩阵：两条 signal 的关键词重合度 > 阈值(0.5) → 归为同组
  4. 每组生成/更新一个 Event
  5. 新 signal 尝试匹配已有 Event（关键词命中≥2个）
```

### 7.2 共识度量（ConsensusEngine）— 四层增强版

```
输入：某 Event 关联的全部 signals（最近24h）

对每层（institutional / trader / media / public）分别计算：

  direction = Σ(sentiment_score[i] × credibility[i]) / Σ(credibility[i])
  
  strength = percentile_rank(signal_count, 30day_history) × 100
  
  # 共识熵计算
  p_bull = count(score > 0.2) / total
  p_bear = count(score < -0.2) / total  
  p_neutral = 1 - p_bull - p_bear
  H = -(p_bull×log(p_bull) + p_bear×log(p_bear) + p_neutral×log(p_neutral))
  coherence = 1 - H / log(3)    # log(3)为最大熵，归一化到[0,1]

综合指标（加权，后续回测校准）：
  overall_direction = weighted_avg([institutional, trader, media, public].direction, 
                                   weights=[0.35, 0.30, 0.20, 0.15])
  overall_strength = max(各层 strength)
  overall_coherence = mean(各层 coherence)
  
注：初始权重基于信号质量递减设定，积累数据后通过回测 IC 校准。
```

### 7.3 趋势/阶段判定（TrendEngine）— 增强版

```
输入：某 Event 的 Consensus 时间序列

阶段判定（基于30日百分位 + 变化率，对齐 DATA_SOURCES.md 五阶段命名）：
  - 萌芽：signal_count < baseline 且 slope > 0，仅 L3 媒体出现，人气榜未上榜
  - 发酵：signal_count > baseline 且 slope > 0，人气榜进入 Top 50，coherence 上升
  - 高潮：heat_ma > mean + 2σ（30 日 95% 分位），微博热搜上榜或人气榜 Top 10
  - 衰退：slope < 0 且 count 仍 > baseline，coherence 开始下降
  - 消退：count ≈ baseline，热搜下榜，事件消化完毕

趋势方向：
  - heating：strength 斜率 > 0 连续 2 期
  - stable：斜率绝对值 < 阈值
  - cooling：strength 斜率 < 0 连续 2 期
```

### 7.4 异动检测（AlertEngine）— 保持架构文档设计

```
触发条件（满足任一即触发，按 change_magnitude 统一排序输出）：
  - 热度突增：当期 heat > 前3期均值 × 3
  - 情绪骤变：sentiment 方向变化 > 0.4（[-1,+1]尺度下）
  - 跨平台扩散：1小时内 event 新增 3+ 平台来源
  - 共识极化：coherence 从 >0.7 突降到 <0.4
  - 层间分歧：cross_layer_divergence > 0.8（新增，对应 smart_money_signal ≠ converge）

输出规范（参考 OKX Anomaly Detection Phase 5）：
  - 必须含 anomaly_pattern 形状分类（见 § 7.6），不能只给数字
  - 必须含触发链（哪几条 signals 触发了 alert，按 source_layer + time 分组）
  - 必须按 change_magnitude DESC 排序，限制 Top 10
```

### 7.5 异动形状分类（AnomalyClassifier）— 新增

> 设计哲学铁律 #3 的直接产物：同样是"异动"，形状决定操作。
> 参考 OKX Sentiment Tracker workflows.md 的 Signal Type 分类思路 + 行为金融文献。

```
输入：某 Event 的 Consensus 时间序列（最近 7 期）

形状判定（按优先级，命中即返回）：

  1. flip（共识翻转）— 最强信号
     条件: overall_direction 跨过 0 轴 + 新方向 coherence > 0.6
     含义: 市场刚刚换了看法，趋势反转开始
     投资动作: 跟反向，仓位逐步建立
     学术根据: Tetlock (2007) 媒体悲观度反转效应

  2. v_reverse（V 字反弹）
     条件: direction 7 期内呈 V 形（先跌后涨过 50% 跌幅）
     含义: 利空已消化或反转完成
     投资动作: 可能是低吸点，需验证基本面
     学术根据: 极端情绪后均值回归（Tetlock 2007）

  3. polarize（共识极化）
     条件: direction 几乎不变（|Δ|<0.1）但 coherence 从 >0.7 跌至 <0.4
     含义: 多空分歧加大，热度仍在但意见分裂 → peak 信号
     投资动作: 准备退出，盈利兑现
     学术根据: Diether et al. (2002) 高分歧 → 低未来收益（月均 -0.79%）

  4. collapse（共识破裂）
     条件: strength 仍位于 70 分位以上但 coherence < 0.3 连续 2 期
     含义: 市场陷入混乱，无主线
     投资动作: 远离该标的
     学术根据: 噪声交易者风险（De Long et al. 1990）

  5. accelerate（共识加速）
     条件: direction 不变 + strength 连续 3 期斜率 > 阈值
     含义: 趋势强化，参与人数持续增加
     投资动作: 趋势跟进，但警惕 public 层入场=peak 信号
     学术根据: Hirshleifer & Teoh (2003) 注意力扩散链

  6. smart_money_divergence（聪明钱背离）— 独家
     条件: cross_layer_divergence > 0.8 且持续 2 期以上
     含义: 机构与散户判断相反
     投资动作: 跟随机构层方向，反向交易散户共识
     学术根据: Da, Engelberg & Gao (2011) 注意力分层独立性

  7. stable（无异动）
     条件: 上述均不满足
     含义: 共识稳定持续，无需特别关注
```

### 7.6 股票池筛选（StockScreener）— 增强：触发链 + 稳定盘

```
输入：所有活跃 Event 的 Consensus + Stage + AnomalyPattern

三个池子（前两个是异动，第三个是参考系 — OKX 设计哲学）：

【共识形成池】
  filter: stage IN (萌芽, 发酵) 且 anomaly_pattern IN (flip→bull, accelerate)
  sort: direction_rank_pct DESC（变化幅度百分位）
  limit: Top 20

【共识瓦解池】
  filter: stage IN (衰退, 消退) 或 anomaly_pattern IN (polarize, collapse)
  sort: coherence 近 3 期下降速度 DESC
  limit: Top 20

【稳定共识池】— 新增（OKX "Stable Majors" 模式）
  filter: strength > 70 分位 + coherence > 0.7 + anomaly_pattern == stable
  sort: strength DESC
  limit: Top 10
  作用: 用户认知锚点。避免只看异动池产生"市场要崩盘/全面爆发"的认知偏差

每只股票输出（必须包含完整触发链）：
  ├─ 基础信息: 股票代码 + 名称 + 行业
  ├─ 关联事件: topic + 首次出现时间 + 持续时长
  ├─ 共识快照: direction / strength / coherence + 各自 24h Δ + 排名百分位
  ├─ 阶段与形状: stage + anomaly_pattern + 投资动作建议
  ├─ 触发链（关键 — 没有此项不许入池）:
  │     按 source_layer 分组、按时间排序的关键 signals 列表
  │     例: 09:30 财联社快讯[institutional, -0.45]
  │         11:00 雪球热议[trader, coherence 0.75→0.32]
  │         14:00 微博热搜[public, heat +320%]
  ├─ 层间观察: smart_money_signal + 各层方向对比
  └─ 风险提示: 反向证据 / 历史相似形态的胜率（如有）

【关键设计】每只股票必须给出"为什么入池"的因果链路。
没有触发链的股票池 = 死数据，用户不敢操作。
```

---

## 八、NLP 情绪分析（增强版降级链）

```
策略优先级：
  1. LLM（gpt-4o-mini / DeepSeek）
     - Prompt 设计：允许 uncertain 输出
     - 输出格式：{"score": float[-1,1], "label": "bullish|bearish|neutral|uncertain", "reasoning": str}
     - 方面级：若文本涉及多只股票，分别打分
  2. SnowNLP
     - 中文情绪 0~1 映射到 -1~+1
     - 金融关键词 boost（保持现有实现）
  3. 关键词匹配
     - 60+ 中英文看涨/看跌关键词
     - 兜底策略

关键设计（来自 LLMQuant 最佳实践）：
  - 允许 uncertain：不强制二选一，降低假信号
  - Few-shot prompt：嵌入 3-5 个金融语境示例
  - 输出连续分数：[-1, +1] 而非离散标签

【关键新增】NLP 模型分歧作为独立 alpha 信号
  - 对同一文本同时调用 LLM + SnowNLP + 关键词三个模型
  - 计算 sentiment_disagreement = std([s_llm, s_snownlp, s_keyword])
  - disagreement 高 → 文本本身模糊（双向消息/政策模糊/管理层套话）
                  → 即使有 sentiment_score 也应降低置信度
  - disagreement 低 → 文本明确，sentiment_score 可信
  - 理论根基: Bryzgalova et al. (NBER 2023) Machine Forecast Disagreement
              异质模型预测标准差作为分歧度量，控制 FF5/q-factor 后仍显著
  - 注意: 不是必须每次都跑三个模型。降级链优先级仍然成立，
         但触发预警时（异动检测命中）回头补跑另外两个模型计算 disagreement
```

---

## 九、数据源配置

### 数据源矩阵（四层分类 + 可信度）

| 层级 | 数据源 | source_layer | credibility | 频率 | 免费 | 信息内容 |
|------|--------|-------------|-------------|------|------|---------|
| **L1 机构** | 东方财富研报 | institutional | 1.0 | daily | ✅ | 评级、目标价、股票 |
| **L1 机构** | 北向资金（陆股通） | institutional | 0.95 | daily | ✅ | 十大活跃股净买入/卖出金额 |
| **L1 机构** | 龙虎榜机构席位 | institutional | 0.95 | daily | ✅ | 机构席位买卖金额、席位数 |
| **L1 机构** | 融资融券余额变动 | institutional | 0.80 | daily | ✅ | 融资净买入、融券卖出、余额 |
| **L2 交易者** | 同花顺热股榜 | trader | 0.85 | 30min | ✅ | 热度值、涨跌、概念标签、连板 |
| **L2 交易者** | 东方财富人气榜 | trader | 0.8 | 30min | ✅ | 排名、排名变化 |
| **L2 交易者** | 雪球社区 | trader | 0.7 | 30min | 需Cookie | 讨论帖、互动量 |
| **L2 交易者** | 富途牛牛 | trader | 0.7 | 30min | 需Token | 港美股热议 |
| **L3 媒体** | 财联社电报 | media | 1.0 | 5min | ✅ | 快讯、阅读量、股票关联 |
| **L3 媒体** | 东方财富快讯 | media | 0.9 | 5min | ✅ | 7x24快讯 |
| **L3 媒体** | 新浪财经7x24 | media | 0.9 | 5min | ✅ | 全球财经实时快讯 |
| **L3 媒体** | 金十数据 | media | 0.85 | 5min | ✅ | 全球宏观快讯、重要性标记 |
| **L3 媒体** | 华尔街见闻 | media | 0.9 | 5min | ✅ | 高质量快讯、机构观点 |
| **L4 大众** | 微博热搜 | public | 0.5 | 30min | 需登录 | 财经热搜词、热度 |
| **L4 大众** | 小红书 KOL | public | 0.5 | daily | 需Cookie | 财经KOL帖子 |

### 各层在共识分析中的角色

| 层级 | 共识分析中的作用 | 信号使用方式 |
|------|---------------|-------------|
| L1 机构 | 方向判断的"锚"——研报评级+资金真实操作 | 高权重参与 direction 计算（研报1.0 + 北向/龙虎榜0.95 + 融资0.80） |
| L2 交易者 | 反映"热钱"关注什么——热度异动 = 共识在形成 | 主要贡献 strength 和 heat 指标 |
| L3 媒体 | 事件发现 + 情绪标注的原始素材 | 文本 NLP 提取 sentiment_score |
| L4 大众 | 极端时做反向指标——全民热议往往是 peak 信号 | 贡献 coherence 的分歧检测 |

### 财经过滤（L4 大众层）

大众层热搜需要财经相关性过滤：
- 关键词命中（股票名/代码/财经术语）
- 或 NLP 判断与金融相关
- 过滤后才进入流水线

---

## 十、数据流水线（遵循架构文档第六节）

```
Scheduler / CLI / Skill 触发
    │
    ▼
CollectorRegistry.collect_all(schedule)
    │ 返回 list[Signal]（含 source_layer + credibility）
    ▼
SentimentAnalyzer.batch_analyze(signals)
    │ 填充 sentiment_score [-1,+1] + sentiment_label（含 uncertain）
    ▼
SignalStore.save_batch(signals)
    │ 去重 + 持久化到 SQLite
    ▼
EventTracker.process(signals)
    │ 聚类 → 创建/更新 Event
    ▼
ConsensusEngine.update(events)
    │ 分层计算共识 → direction/strength/coherence
    ▼
TrendEngine.update(events)
    │ 时序分析 → 阶段判定
    ▼
AlertEngine.check(events)
    │ 异动检测 → 触发预警
    ▼
StockScreener.generate_pools()
    │ 共识形成池 + 共识瓦解池
    ▼
[输出] CLI 展示 / HTML 报告 / Skill 响应
```

---

## 十一、接口层设计

### CLI 命令（扩展架构文档）

```
sentiment collect              # 手动触发采集流水线
sentiment events               # 活跃事件列表
sentiment event "茅台"          # 单事件详情（含共识三维度）
sentiment consensus            # 共识概览（形成池 + 瓦解池）
sentiment pool emerging        # 共识形成池
sentiment pool fading          # 共识瓦解池
sentiment pool stable          # 稳定共识盘
sentiment hot                  # 当前热点排名
sentiment track "AI芯片"       # 加入追踪列表
sentiment alerts               # 最近异动
sentiment report               # 生成 HTML 日报
sentiment sources              # 数据源状态
sentiment daemon               # 启动定时调度（前台运行）
```

### HTML Report

日报内容：
- 今日共识形成池（Top 10）+ 共识瓦解池（Top 10）
- 活跃事件时间线（含阶段标记）
- 共识趋势图（ECharts：direction/strength/coherence 三线）
- 异动事件列表
- 专业层 vs 大众层共识对比

### Agent Skill

支持自然语言查询：
- "现在市场在关注什么" → 热点事件 + 共识方向
- "茅台市场怎么看" → 该事件的完整共识分析
- "哪些股票共识正在形成" → 共识形成池
- "今天有什么异动" → AlertEngine 结果

---

## 十二、配置管理（保持架构文档设计 + 新增）

```python
@dataclass
class Config:
    # 数据库
    db_path: str = "~/.market-sentiment-tracker/sentiment.db"
    
    # 采集器凭证
    xhs_cookie: str = ""
    xhs_xs: str = ""
    xueqiu_cookie: str = ""
    
    # NLP
    llm_api_key: str = ""
    llm_base_url: str = ""
    
    # 阈值（保持原设计）
    event_similarity_threshold: float = 0.5
    alert_heat_multiplier: float = 3.0
    alert_sentiment_change: float = 0.4       # ← 调整为[-1,+1]尺度
    trend_ma_window: int = 3
    event_stale_hours: int = 48
    
    # 新增：共识引擎
    consensus_percentile_window: int = 30     # 百分位计算窗口（天）
    consensus_peak_percentile: float = 0.95   # peak 阈值
    consensus_coherence_drop: float = 0.2     # 衰退期触发的 coherence 下降量
    
    # 新增：调度
    schedule_morning: str = "08:00"
    schedule_midday: str = "11:30"
    schedule_evening: str = "16:00"
```

---

## 十三、里程碑（基于架构文档调整）

| 阶段 | 交付 | 核心能力 | 依赖 |
|------|------|---------|------|
| **M1** ✅ | collectors + CLI 验证 | 数据源可拉取 | - |
| **M2** | domain + store + 采集入库流水线 | Signal 自动入库 + 手动触发 | M1 |
| **M3** | analyzer 增强 + event_tracker | NLP[-1,+1] + 事件聚类 | M2 |
| **M4** | consensus_engine + trend_engine | 分层共识度量 + 阶段判定 | M3 |
| **M5** | stock_screener + alert_engine | 两个股票池 + 异动预警 | M4 |
| **M6** | scheduler + CLI 完善 | 定时三段采集 + 全部命令 | M5 |
| **M7** | HTML report + Agent Skill | 日报 + 自然语言查询 | M6 |
| **M8** | 大众层集成（hot-radar） | 微博/百度/抖音/头条热搜 | M6 |

---

## 十四、调度模式

### 定时调度（兜底保证数据积累）

| 频率 | 执行内容 | 数据源 |
|------|---------|--------|
| 盘前 08:00 | 全量采集 → 事件聚类 → 共识计算 → 生成当日关注池 | 全部 |
| 盘中 11:30 | 增量采集 → 更新共识 → 异动检测 | 财联社、东财快讯、人气榜 |
| 盘后 16:00 | 全量采集 → 趋势结算 → 日报生成 | 全部 |

### 手动触发（随时可用）

- CLI 命令：`sentiment collect` 手动触发采集流水线
- CLI 命令：`sentiment events / hot / track / alerts / report` 查询和报告
- Agent Skill：自然语言对话查询（"XX股票市场怎么看"）

两者共享同一条流水线，区别仅是触发方式。

---

## 十五、不做的事（YAGNI）

| 不做 | 原因 |
|------|------|
| Web 面板 / 实时推送 | 个人使用，CLI + HTML 足够 |
| Redis 缓存 | 本地 SQLite 完全胜任 |
| FinBERT / transformers | 安装重 2GB+，LLM + SnowNLP 降级链够用 |
| 自动交易 / 下单 | 工具定位是信号源，不做执行 |
| 港美股深度支持 | 首期聚焦 A 股，港美股仅在数据源有覆盖时顺带 |
| 加权比例的预设 | 专业层/大众层先等权，积累数据后回测校准 |

---

## 十六、设计决策记录

| # | 决策 | 理由 |
|---|------|------|
| D1 | sentiment_score 范围 [-1,+1] | LLMQuant 实证：连续分数优于宽范围离散值 |
| D2 | 允许 uncertain 标签 | 避免强制判断产生假信号，夏普从 1.42→2.43 |
| D3 | coherence 用共识熵而非 1-std/50 | 信息论基础，三分类（bull/bear/neutral）天然适配 |
| D4 | strength 用30日百分位排名 | 自适应标准化，不受量纲和数据源数量变化影响 |
| D5 | 专业层/大众层分开度量 | 不同声音代表不同群体，混合会损失信息（Da et al. 2011 实证） |
| D6 | 95%分位触发 peak | TradeAlgo 实证：95分位后 64% 概率均值回归 |
| D7 | 定时+手动双模式 | 定时保证数据积累，手动满足即时需求 |
| D8 | StockScreener 新增 | 将引擎输出转化为直接可用的选股结果 |
| D9 | Δ 量为一等公民 | Tetlock (2007) + Diether (2002) 实证：变化量预测力为水平量 2-3 倍 |
| D10 | cross_layer_divergence 作为核心信号 | Da, Engelberg & Gao (2011)：四层注意力几乎不相关，分歧本身就是 alpha |
| D11 | anomaly_pattern 形状分类 | OKX 工业实践 + 行为金融实证：形状决定操作，单纯阈值无指导意义 |
| D12 | 第三个稳定盘池子 | OKX "Stable Majors" 模式：避免只看异动池产生认知偏差 |
| D13 | 触发链作为股票池必填 | 没有因果链路 = 用户不敢操作，OKX Phase 4 验证 |
| D14 | sentiment_disagreement NLP 模型间方差 | Bryzgalova et al. (NBER 2023) 机器预测分歧 → alpha |
| D15 | symbols 改为 dict[str, float] | RavenPack 工业实践：一篇新闻对不同股票相关度不同 |
| D16 | 原子能力 + Workflow 编排架构 | OKX 设计哲学：原子能力可复用、workflows 文档化便于迭代 |

---

#
## 十七、输出报告模板（Schema-locked Reports）

> OKX 设计哲学：固定 Markdown 模板让 LLM 输出**可预测、可比对、可批量复用**。
> 每个核心 CLI 命令必须按指定模板输出，不允许自由发挥。

### 17.1 `sentiment consensus` — 共识概览日报模板

```markdown
## 市场共识日报 — {date}

**市场温度**: {temperature}/100  ({label})

### 一图速览（变化最大的 Top 5 事件）
| 排名 | 事件 | 方向 Δ24h | 强度 Δ24h | 一致性 Δ24h | 异动形状 |
|------|------|----------|----------|------------|---------|
| 1 | 茅台年内第三次调价 | -0.45 | +35pp | -0.43 | polarize |
| ... | ... | ... | ... | ... | ... |

### 共识形成池 Top 10（看新机会）
| 股票 | 事件 | 方向 | 强度 | 形状 | 触发链摘要 |
| 贵州茅台 | ... | +0.62 | 89 分位 | accelerate | 财联社+雪球+人气榜 |
| ... |

### 共识瓦解池 Top 10（看风险）
| 股票 | 事件 | coherence 跌幅 | 形状 | 触发链摘要 |
| 宁德时代 | 海外订单不达预期 | 0.75→0.32 | polarize | 研报下调+雪球分歧 |
| ... |

### 稳定共识盘 Top 5（市场锚）
| 股票 | 方向 | 强度 | 持续天数 |
| 工商银行 | +0.35 | 78 分位 | 14 |
| ... |

### 聪明钱信号（cross_layer_divergence > 0.8）
- {股票}: 机构看涨 +0.6 / 散户看跌 -0.5 → 可能是底部
- ...
```

### 17.2 `sentiment event <topic>` — 单事件深挖模板

```markdown
## 事件: {topic}

**当前阶段**: {stage} | **异动形状**: {anomaly_pattern} | **建议关注度**: {★★★}

### 共识快照（含 Δ）
| 维度 | 当前 | 24h 前 | 7d 前 | 排名百分位 |
| direction | +0.45 | +0.62 | -0.10 | 92% |
| strength  | 78 分位 | 65 分位 | 30 分位 | 85% |
| coherence | 0.52 | 0.78 | 0.45 | 70% |

### 四层共识对比
| 层 | direction | strength | coherence | signal_count |
| institutional | ... | ... | ... | ... |
| trader        | ... |
| media         | ... |
| public        | ... |

**smart_money_signal**: {pro_bull_pub_bear} → 机构看好，散户看空，可能是底部

### 7 日趋势曲线
[ASCII chart 或 echarts 数据]

### 关键信号触发链（按时间）
- 09:30 [institutional, 财联社] 标题... [score=+0.55]
- 11:00 [trader, 雪球] 标题... [score=+0.32, coherence 下降]
- 14:00 [public, 微博热搜] 标题... [热度 +320%]

### 操作建议（基于 anomaly_pattern）
{根据形状自动生成建议文字}

### 相关股票（按 relevance DESC）
| 股票 | 相关度 | 个股共识 |
| ... |
```

### 17.3 `sentiment alerts` — 异动扫描模板

```markdown
## 异动扫描报告 — 最近 {hours}h

### Top 10 异动（按 change_magnitude DESC）
| 排名 | 事件 | 形状 | 触发条件 | 关键证据 |
| 1 | 茅台调价 | polarize | coherence 0.78→0.32 | [新闻+雪球分歧] |
| ... |

### 各形状分类汇总
- **flip（翻转）**: 3 起 — {事件列表}
- **polarize（极化）**: 5 起
- **v_reverse（V反）**: 2 起
- **collapse（破裂）**: 1 起
- **smart_money_divergence（聪明钱背离）**: 2 起

### 稳定盘（无异动的高热点，作为参照）
| 事件 | 持续天数 | 状态 |
| ... |
```

**报告设计原则（强制约束 LLM）**：
1. 必须按模板顺序输出，不允许重排
2. 异动池 + 稳定盘必须**同时**呈现（避免认知偏差）
3. 每个数字必须带上下文（百分位、Δ、排名）
4. 形状分类必须给出对应操作建议
5. 触发链必须按时间排序，并标注 source_layer

---


