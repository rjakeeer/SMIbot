"""Formatters — render analysis results as Telegram-friendly messages."""

from __future__ import annotations

from app.analysis.comparator import ComparisonReport, SourceReport
from app.database.models import SourceType

# Emoji helpers
_SENTIMENT_EMOJI = {
    "positive": "🟢",
    "neutral": "🟡",
    "negative": "🔴",
    "unknown": "⚪",
}

_SOURCE_EMOJI = {
    SourceType.TELEGRAM: "📨",
    SourceType.TWITTER: "🐦",
}


def format_source_report(report: SourceReport) -> str:
    """Format a single source report as a Telegram message block."""
    emoji = _SOURCE_EMOJI.get(report.source_type, "📰")
    sent_emoji = _SENTIMENT_EMOJI.get(report.sentiment_label, "⚪")

    lines = [
        f"{emoji} <b>{report.handle}</b> ({report.source_type.value})",
        f"   Постов проанализировано: <b>{report.posts_count}</b>",
    ]

    if report.posts_count == 0:
        lines.append("   ⚠️ Посты не найдены по заданным ключевым словам")
        return "\n".join(lines)

    lines.append(
        f"   Тональность: {sent_emoji} <b>{report.sentiment_label}</b> "
        f"(уверенность: {report.sentiment_score:.0%})"
    )

    if report.top_keywords:
        kw_str = ", ".join(kw for kw, _ in report.top_keywords[:5])
        lines.append(f"   🔑 Ключевые слова: {kw_str}")

    return "\n".join(lines)


def format_comparison(report: ComparisonReport) -> str:
    """Format a full comparison report for Telegram."""
    header = (
        f"📊 <b>Сравнительный анализ</b>\n"
        f"🔍 Запрос: <i>{', '.join(report.keywords_query)}</i>\n"
        f"{'━' * 30}"
    )

    source_blocks = [format_source_report(sr) for sr in report.sources]

    # Summary line
    sentiments = [
        f"{_SENTIMENT_EMOJI.get(sr.sentiment_label, '⚪')} {sr.handle}"
        for sr in report.sources
        if sr.posts_count > 0
    ]

    footer_lines = [f"{'━' * 30}"]
    if sentiments:
        footer_lines.append(f"📝 <b>Итого:</b> {' | '.join(sentiments)}")

    parts = [header] + source_blocks + footer_lines
    return "\n\n".join(parts)


def format_source_list(sources: list[tuple[str, str, str]]) -> str:
    """Format a list of saved sources.

    Args:
        sources: list of (handle, type, title) tuples.
    """
    if not sources:
        return "📭 У вас пока нет сохранённых источников.\nДобавьте через /add_source"

    lines = ["📋 <b>Ваши источники:</b>\n"]
    for i, (handle, stype, title) in enumerate(sources, 1):
        emoji = "📨" if stype == "telegram" else "🐦"
        display = title or handle
        lines.append(f"  {i}. {emoji} <b>{display}</b> — <code>{handle}</code>")

    return "\n".join(lines)
