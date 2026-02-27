"""Sentiment analysis using a HuggingFace transformer model."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from functools import lru_cache

from transformers import pipeline

from app.config import settings

logger = logging.getLogger(__name__)


@dataclass
class SentimentResult:
    """Result of sentiment analysis for a single text."""

    label: str          # "positive" / "neutral" / "negative"
    score: float        # confidence 0..1
    original_label: str # raw model label


# Label mapping for the rubert-base-cased-sentiment model
_LABEL_MAP: dict[str, str] = {
    "POSITIVE": "positive",
    "NEGATIVE": "negative",
    "NEUTRAL": "neutral",
    # Some models use LABEL_0 / LABEL_1 / LABEL_2
    "LABEL_0": "neutral",
    "LABEL_1": "positive",
    "LABEL_2": "negative",
}


@lru_cache(maxsize=1)
def _get_pipeline():
    """Load the sentiment model (cached — only loaded once)."""
    logger.info("Loading sentiment model '%s'…", settings.sentiment_model)
    return pipeline(
        "text-classification",
        model=settings.sentiment_model,
        tokenizer=settings.sentiment_model,
        truncation=True,
        max_length=512,
    )


def analyze_sentiment(texts: list[str]) -> list[SentimentResult]:
    """Run sentiment analysis on a list of texts.

    Returns one SentimentResult per input text.
    """
    if not texts:
        return []

    pipe = _get_pipeline()

    results: list[SentimentResult] = []
    # Process in batches to avoid OOM on large inputs
    batch_size = 32
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        predictions = pipe(batch)
        for pred in predictions:
            raw_label = pred["label"].upper()
            mapped = _LABEL_MAP.get(raw_label, "neutral")
            results.append(
                SentimentResult(
                    label=mapped,
                    score=round(pred["score"], 4),
                    original_label=pred["label"],
                )
            )

    return results


def aggregate_sentiment(results: list[SentimentResult]) -> tuple[str, float]:
    """Compute the dominant sentiment and average confidence.

    Returns:
        (dominant_label, average_score)
    """
    if not results:
        return "neutral", 0.0

    counts: dict[str, int] = {"positive": 0, "neutral": 0, "negative": 0}
    total_score = 0.0
    for r in results:
        counts[r.label] = counts.get(r.label, 0) + 1
        total_score += r.score

    dominant = max(counts, key=lambda k: counts[k])
    avg_score = total_score / len(results)
    return dominant, round(avg_score, 4)
