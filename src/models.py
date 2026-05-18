"""Data models for market sentiment tracker"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class Article:
    """新闻文章"""
    id: str
    title: str
    source_name: str
    market: str
    published_at: datetime
    summary: Optional[str] = None
    content: Optional[str] = None
    url: Optional[str] = None
    sentiment: Optional[str] = None  # bullish / bearish / neutral
    sentiment_score: Optional[float] = None  # -100 to +100
    sentiment_label: Optional[str] = None  # 中文标签
    related_symbols: list[str] = field(default_factory=list)
    keywords: list[str] = field(default_factory=list)


@dataclass
class SocialPost:
    """社交媒体帖子"""
    id: str
    content: str
    author: str
    source_name: str
    market: str
    published_at: datetime
    likes: int = 0
    comments: int = 0
    sentiment: Optional[str] = None
    related_symbols: list[str] = field(default_factory=list)


@dataclass
class SentimentScore:
    """综合情绪评分"""
    symbol: str
    symbol_name: str
    score: int  # -100 to +100
    news_score: float
    news_count: int
    social_score: float
    social_count: int
    analyst_score: float
    updated_at: datetime


@dataclass
class SentimentTrend:
    """情绪趋势数据点"""
    date: datetime
    score: int
    news_count: int = 0
    social_count: int = 0


@dataclass
class SectorSentiment:
    """板块情绪"""
    name: str
    score: int
    trend: int  # positive/negative direction
    heat_level: int  # 1-5
    stock_count: int = 0


@dataclass
class SocialHotStock:
    """社交媒体热门股票"""
    symbol: str
    name: str
    mention_count: int
    sentiment_score: int = 0
    keywords: list[str] = field(default_factory=list)
    heat: int = 1  # 1-5 for display


@dataclass
class MoodDistribution:
    """情绪分布"""
    symbol: str
    symbol_name: str
    bullish: int
    bearish: int
    neutral: int
    sources: list[str] = field(default_factory=list)


@dataclass
class TrendingTopic:
    """热门话题"""
    topic: str
    mention_count: int
    sentiment_score: int = 0
    related_symbols: list[str] = field(default_factory=list)


@dataclass
class MarketOverview:
    """市场概览"""
    market: str
    overall_score: int
    sentiment_label: str
    news_sentiment: int
    social_sentiment: int
    flow_sentiment: int
    stock_count: int
    news_count: int
    social_count: int
    top_bullish: list = field(default_factory=list)
    top_bearish: list = field(default_factory=list)
    hot_sectors: list = field(default_factory=list)
    updated_at: datetime = field(default_factory=datetime.now)


@dataclass
class AnalysisResult:
    """NLP分析结果"""
    score: float  # -100 to +100
    label: str  # bullish / bearish / neutral
    label_zh: str  # 看涨 / 看跌 / 中性
    confidence: float  # 0 to 1
