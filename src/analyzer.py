"""Sentiment analysis engine - multi-strategy NLP"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Optional


@dataclass
class AnalysisResult:
    """NLP分析结果"""
    score: float  # -100 to +100
    label: str  # bullish / bearish / neutral
    label_zh: str  # 看涨 / 看跌 / 中性
    confidence: float  # 0 to 1


class SentimentAnalyzer:
    """多策略情绪分析引擎

    Strategy priority:
    1. LLM-based (OpenAI/local) - highest accuracy
    2. Transformer model (FinBERT/Chinese-FinBERT) - good for domain
    3. SnowNLP + rule-based - fast fallback for Chinese
    4. Keyword-based - ultimate fallback
    """

    def __init__(self):
        self._llm_client = None
        self._transformer = None
        self._strategy = self._detect_best_strategy()

    def analyze(self, text: str) -> AnalysisResult:
        """分析文本情绪"""
        if not text or not text.strip():
            return AnalysisResult(score=0, label="neutral", label_zh="中性", confidence=0.0)

        if self._strategy == "llm":
            return self._analyze_llm(text)
        elif self._strategy == "transformer":
            return self._analyze_transformer(text)
        elif self._strategy == "snownlp":
            return self._analyze_snownlp(text)
        else:
            return self._analyze_keywords(text)

    def _detect_best_strategy(self) -> str:
        """检测可用的最佳分析策略"""
        if os.getenv("SENTIMENT_OPENAI_KEY"):
            return "llm"
        # 跳过 transformer，中文金融模型兼容性差，直接用 snownlp + 关键词增强
        try:
            import snownlp
            return "snownlp"
        except ImportError:
            pass
        return "keywords"

    def _analyze_llm(self, text: str) -> AnalysisResult:
        """使用 LLM 进行情绪分析"""
        import openai

        if not self._llm_client:
            self._llm_client = openai.OpenAI(api_key=os.getenv("SENTIMENT_OPENAI_KEY"))

        prompt = (
            "分析以下金融新闻/评论的市场情绪。返回JSON格式：\n"
            '{"score": <-100到+100的整数>, "label": "<bullish|bearish|neutral>", "confidence": <0-1>}\n'
            f"\n文本: {text[:500]}"
        )

        try:
            resp = self._llm_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                temperature=0,
                max_tokens=100,
            )
            import json
            data = json.loads(resp.choices[0].message.content)
            label_zh = {"bullish": "看涨", "bearish": "看跌", "neutral": "中性"}.get(data["label"], "中性")
            return AnalysisResult(
                score=max(-100, min(100, data["score"])),
                label=data["label"],
                label_zh=label_zh,
                confidence=data.get("confidence", 0.8),
            )
        except Exception:
            return self._analyze_snownlp(text)

    def _analyze_transformer(self, text: str) -> AnalysisResult:
        """使用 FinBERT 或中文金融BERT进行情绪分析"""
        if not self._transformer:
            from transformers import pipeline
            # Use Chinese financial sentiment model if available
            model_name = "yiyanghkust/finbert-tone"  # fallback to English FinBERT
            if self._is_chinese(text):
                model_name = "hw2942/bert-base-chinese-finetuning-financial-news-sentiment-v2"
            try:
                self._transformer = pipeline("sentiment-analysis", model=model_name)
            except Exception:
                self._transformer = pipeline("sentiment-analysis", model="yiyanghkust/finbert-tone")

        try:
            result = self._transformer(text[:512])[0]
            label_map = {
                "positive": ("bullish", "看涨"),
                "negative": ("bearish", "看跌"),
                "neutral": ("neutral", "中性"),
            }
            label, label_zh = label_map.get(result["label"].lower(), ("neutral", "中性"))
            confidence = result["score"]

            # Convert to -100 to +100 scale
            if label == "bullish":
                score = confidence * 100
            elif label == "bearish":
                score = -confidence * 100
            else:
                score = 0

            return AnalysisResult(score=score, label=label, label_zh=label_zh, confidence=confidence)
        except Exception:
            return self._analyze_snownlp(text)

    def _analyze_snownlp(self, text: str) -> AnalysisResult:
        """使用 SnowNLP 进行中文情绪分析"""
        try:
            from snownlp import SnowNLP
            s = SnowNLP(text)
            raw_score = s.sentiments  # 0 to 1, 1 = positive

            # Apply financial domain keyword boost
            boost = self._keyword_boost(text)
            adjusted = (raw_score - 0.5) * 200 + boost  # Map to -100 to +100
            adjusted = max(-100, min(100, adjusted))

            if adjusted >= 20:
                label, label_zh = "bullish", "看涨"
            elif adjusted <= -20:
                label, label_zh = "bearish", "看跌"
            else:
                label, label_zh = "neutral", "中性"

            return AnalysisResult(score=adjusted, label=label, label_zh=label_zh, confidence=0.6)
        except Exception:
            return self._analyze_keywords(text)

    def _analyze_keywords(self, text: str) -> AnalysisResult:
        """关键词匹配兜底策略"""
        bullish_kw = [
            "利好", "上涨", "突破", "新高", "放量", "涨停", "大涨", "强势",
            "买入", "增持", "超预期", "景气", "回暖", "反弹", "牛市",
            "rally", "bullish", "surge", "breakout", "upgrade", "outperform",
            "beat", "growth", "positive", "strong",
        ]
        bearish_kw = [
            "利空", "下跌", "暴跌", "跌停", "减持", "亏损", "风险",
            "下行", "衰退", "熊市", "爆雷", "违约", "退市", "暴雷",
            "crash", "bearish", "plunge", "downgrade", "underperform",
            "miss", "decline", "negative", "weak", "recession",
        ]

        text_lower = text.lower()
        bull_count = sum(1 for kw in bullish_kw if kw in text_lower)
        bear_count = sum(1 for kw in bearish_kw if kw in text_lower)

        total = bull_count + bear_count
        if total == 0:
            return AnalysisResult(score=0, label="neutral", label_zh="中性", confidence=0.3)

        score = (bull_count - bear_count) / total * 80
        if score >= 20:
            label, label_zh = "bullish", "看涨"
        elif score <= -20:
            label, label_zh = "bearish", "看跌"
        else:
            label, label_zh = "neutral", "中性"

        return AnalysisResult(score=score, label=label, label_zh=label_zh, confidence=0.4)

    def _keyword_boost(self, text: str) -> float:
        """金融领域关键词增强"""
        boost = 0.0
        positive_boost = ["涨停", "新高", "利好", "突破", "大涨", "超预期"]
        negative_boost = ["跌停", "暴跌", "利空", "爆雷", "亏损", "退市"]

        for kw in positive_boost:
            if kw in text:
                boost += 15
        for kw in negative_boost:
            if kw in text:
                boost -= 15

        return max(-50, min(50, boost))

    def _is_chinese(self, text: str) -> bool:
        """判断文本是否为中文"""
        chinese_chars = sum(1 for c in text if '\u4e00' <= c <= '\u9fff')
        return chinese_chars / max(len(text), 1) > 0.3
