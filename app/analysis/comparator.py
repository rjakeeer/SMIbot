"""Comparator — orchestrates source fetching + analysis for side-by-side comparison."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

from app.analysis.keywords import extract_keywords
from app.analysis.sentiment import SentimentResult, aggregate_sentiment, analyze_sentiment
from app.database.models import SourceType
from app.parsers.base import BaseParser, PostData
from app.parsers.telegram_parser import TelegramParser
from app.parsers.twitter_parser import TwitterParser

logger = logging.getLogger(__name__)


@dataclass
class SourceReport:
    """Analysis result for a single source."""

    handle: str
    source_type: SourceType
    posts_count: int
    sentiment_label: str
    sentiment_score: float
    top_keywords: list[tuple[str, float]]
    sentiment_details: list[SentimentResult] = field(default_factory=list)


@dataclass
class ComparisonReport:
    """Side-by-side comparison of multiple sources."""

    keywords_query: list[str]
    sources: list[SourceReport]


# Singleton parsers
_telegram_parser: TelegramParser | None = None
_twitter_parser: TwitterParser | None = None


def _get_parser(source_type: SourceType) -> BaseParser:
    global _telegram_parser, _twitter_parser

    if source_type == SourceType.TELEGRAM:
        if _telegram_parser is None:
            _telegram_parser = TelegramParser()
        return _telegram_parser
    elif source_type == SourceType.TWITTER:
        if _twitter_parser is None:
            _twitter_parser = TwitterParser()
        return _twitter_parser
    else:
        raise ValueError(f"Unknown source type: {source_type}")


async def compare_sources(
    sources: list[tuple[str, SourceType]],
    keywords: list[str],
    limit: int = 50,
) -> ComparisonReport:
    """Fetch posts from each source, run analysis, and build a comparison.

    Args:
        sources: list of (handle, source_type) pairs.
        keywords: search keywords.
        limit: max posts per source.

    Returns:
        ComparisonReport with per-source analysis.
    """
    reports: list[SourceReport] = []

    for handle, stype in sources:
        parser = _get_parser(stype)

        logger.info("Fetching posts from %s:%s …", stype.value, handle)
        posts: list[PostData] = await parser.fetch_posts(handle, keywords, limit)

        if not posts:
            reports.append(
                SourceReport(
                    handle=handle,
                    source_type=stype,
                    posts_count=0,
                    sentiment_label="unknown",
                    sentiment_score=0.0,
                    top_keywords=[],
                )
            )
            continue

        texts = [p.text for p in posts]

        # Sentiment
        sent_results = analyze_sentiment(texts)
        dominant_label, avg_score = aggregate_sentiment(sent_results)

        # Keywords
        top_kw = extract_keywords(texts, top_n=10)

        reports.append(
            SourceReport(
                handle=handle,
                source_type=stype,
                posts_count=len(posts),
                sentiment_label=dominant_label,
                sentiment_score=avg_score,
                top_keywords=top_kw,
                sentiment_details=sent_results,
            )
        )

    return ComparisonReport(keywords_query=keywords, sources=reports)
