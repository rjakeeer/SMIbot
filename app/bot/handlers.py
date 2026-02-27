"""Telegram bot conversation handlers."""

from __future__ import annotations

import logging

from sqlalchemy import select
from telegram import ReplyKeyboardMarkup, ReplyKeyboardRemove, Update
from telegram.constants import ParseMode
from telegram.ext import (
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

from app.analysis.comparator import compare_sources
from app.bot.formatters import format_comparison, format_source_list
from app.database.models import AnalysisRequest, AnalysisResult, Source, SourceType
from app.database.session import async_session

logger = logging.getLogger(__name__)

# ── Conversation states ──
(
    ADD_SOURCE_TYPE,
    ADD_SOURCE_HANDLE,
    COMPARE_SELECT_SOURCES,
    COMPARE_KEYWORDS,
) = range(4)


# ═══════════════════════════════════════════════════════
# /start
# ═══════════════════════════════════════════════════════

async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Welcome message."""
    text = (
        "👋 <b>Привет! Я SMIbot</b>\n\n"
        "Я помогу вам сравнить тональность и ключевые темы "
        "из разных новостных источников — Telegram-каналов и Twitter/X аккаунтов.\n\n"
        "📌 <b>Команды:</b>\n"
        "/add_source — добавить источник\n"
        "/my_sources — ваши источники\n"
        "/compare — сравнить источники по теме\n"
        "/help — справка"
    )
    await update.message.reply_text(text, parse_mode=ParseMode.HTML)


# ═══════════════════════════════════════════════════════
# /help
# ═══════════════════════════════════════════════════════

async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = (
        "ℹ️ <b>Как пользоваться SMIbot</b>\n\n"
        "1️⃣ Добавьте источники через /add_source\n"
        "   • Telegram-канал (например: <code>durov</code>)\n"
        "   • Twitter/X аккаунт (например: <code>elonmusk</code>)\n\n"
        "2️⃣ Запустите сравнение через /compare\n"
        "   • Выберите 2+ источника\n"
        "   • Введите ключевые слова темы\n"
        "   • Получите анализ тональности и ключевых слов\n\n"
        "3️⃣ Посмотрите свои источники через /my_sources\n\n"
        "🔧 Бот использует NLP-модель для анализа тональности "
        "и TF-IDF для извлечения ключевых слов."
    )
    await update.message.reply_text(text, parse_mode=ParseMode.HTML)


# ═══════════════════════════════════════════════════════
# /my_sources
# ═══════════════════════════════════════════════════════

async def cmd_my_sources(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    async with async_session() as session:
        result = await session.execute(
            select(Source).where(Source.added_by == user_id)
        )
        sources = result.scalars().all()

    items = [(s.handle, s.type.value, s.title) for s in sources]
    text = format_source_list(items)
    await update.message.reply_text(text, parse_mode=ParseMode.HTML)


# ═══════════════════════════════════════════════════════
# /add_source — conversation
# ═══════════════════════════════════════════════════════

async def add_source_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    keyboard = [["📨 Telegram", "🐦 Twitter/X"]]
    await update.message.reply_text(
        "Выберите тип источника:",
        reply_markup=ReplyKeyboardMarkup(keyboard, one_time_keyboard=True, resize_keyboard=True),
    )
    return ADD_SOURCE_TYPE


async def add_source_type(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = update.message.text.lower()
    if "telegram" in text:
        context.user_data["source_type"] = SourceType.TELEGRAM
        await update.message.reply_text(
            "Введите username Telegram-канала (без @):",
            reply_markup=ReplyKeyboardRemove(),
        )
    elif "twitter" in text or "x" in text:
        context.user_data["source_type"] = SourceType.TWITTER
        await update.message.reply_text(
            "Введите username Twitter/X аккаунта (без @):",
            reply_markup=ReplyKeyboardRemove(),
        )
    else:
        await update.message.reply_text("Пожалуйста, выберите Telegram или Twitter/X.")
        return ADD_SOURCE_TYPE

    return ADD_SOURCE_HANDLE


async def add_source_handle(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    handle = update.message.text.strip().lstrip("@")
    source_type: SourceType = context.user_data["source_type"]
    user_id = update.effective_user.id

    # Check for duplicates
    async with async_session() as session:
        existing = await session.execute(
            select(Source).where(
                Source.handle == handle,
                Source.type == source_type,
                Source.added_by == user_id,
            )
        )
        if existing.scalar_one_or_none():
            await update.message.reply_text(
                f"⚠️ Источник <code>{handle}</code> уже добавлен!",
                parse_mode=ParseMode.HTML,
            )
            return ConversationHandler.END

        new_source = Source(
            type=source_type,
            handle=handle,
            added_by=user_id,
        )
        session.add(new_source)
        await session.commit()

    emoji = "📨" if source_type == SourceType.TELEGRAM else "🐦"
    await update.message.reply_text(
        f"✅ Источник добавлен: {emoji} <code>{handle}</code>",
        parse_mode=ParseMode.HTML,
    )
    return ConversationHandler.END


# ═══════════════════════════════════════════════════════
# /compare — conversation
# ═══════════════════════════════════════════════════════

async def compare_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    user_id = update.effective_user.id

    async with async_session() as session:
        result = await session.execute(
            select(Source).where(Source.added_by == user_id)
        )
        sources = result.scalars().all()

    if len(sources) < 2:
        await update.message.reply_text(
            "❌ Нужно минимум 2 источника для сравнения.\n"
            "Добавьте через /add_source",
            parse_mode=ParseMode.HTML,
        )
        return ConversationHandler.END

    # Store sources for selection
    context.user_data["available_sources"] = {
        str(i): s for i, s in enumerate(sources, 1)
    }
    context.user_data["selected_sources"] = []

    lines = ["Выберите источники для сравнения (отправляйте номера по одному, /done когда закончите):\n"]
    for i, s in enumerate(sources, 1):
        emoji = "📨" if s.type == SourceType.TELEGRAM else "🐦"
        lines.append(f"  {i}. {emoji} {s.handle}")

    await update.message.reply_text("\n".join(lines), reply_markup=ReplyKeyboardRemove())
    return COMPARE_SELECT_SOURCES


async def compare_select(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = update.message.text.strip()

    if text == "/done":
        selected = context.user_data.get("selected_sources", [])
        if len(selected) < 2:
            await update.message.reply_text("Выберите минимум 2 источника!")
            return COMPARE_SELECT_SOURCES
        await update.message.reply_text(
            "🔍 Введите ключевые слова через запятую\n"
            "(например: <i>экономика, инфляция, курс</i>):",
            parse_mode=ParseMode.HTML,
        )
        return COMPARE_KEYWORDS

    available = context.user_data.get("available_sources", {})
    if text not in available:
        await update.message.reply_text("Неверный номер, попробуйте ещё раз или /done")
        return COMPARE_SELECT_SOURCES

    source = available[text]
    selected: list = context.user_data.setdefault("selected_sources", [])

    # Avoid duplicates
    if any(s.id == source.id for s in selected):
        await update.message.reply_text("Этот источник уже выбран!")
        return COMPARE_SELECT_SOURCES

    selected.append(source)
    emoji = "📨" if source.type == SourceType.TELEGRAM else "🐦"
    await update.message.reply_text(
        f"✅ Добавлен: {emoji} {source.handle} (выбрано: {len(selected)})\n"
        "Отправьте ещё номер или /done"
    )
    return COMPARE_SELECT_SOURCES


async def compare_keywords(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    raw = update.message.text.strip()
    keywords = [kw.strip() for kw in raw.split(",") if kw.strip()]

    if not keywords:
        await update.message.reply_text("Введите хотя бы одно ключевое слово!")
        return COMPARE_KEYWORDS

    selected_sources: list[Source] = context.user_data["selected_sources"]
    sources_input = [(s.handle, s.type) for s in selected_sources]

    await update.message.reply_text("⏳ Анализирую, это может занять некоторое время…")

    try:
        report = await compare_sources(sources_input, keywords)
    except Exception as exc:
        logger.error("Comparison failed: %s", exc, exc_info=True)
        await update.message.reply_text(
            f"❌ Ошибка при анализе: {exc}\nПопробуйте позже.",
        )
        return ConversationHandler.END

    # Save to DB
    user_id = update.effective_user.id
    try:
        async with async_session() as session:
            req = AnalysisRequest(
                user_id=user_id,
                keywords=", ".join(keywords),
            )
            session.add(req)
            await session.flush()

            for sr, source_obj in zip(report.sources, selected_sources):
                result = AnalysisResult(
                    request_id=req.id,
                    source_id=source_obj.id,
                    posts_analyzed=sr.posts_count,
                    sentiment_label=sr.sentiment_label,
                    sentiment_score=sr.sentiment_score,
                    key_phrases={"keywords": [kw for kw, _ in sr.top_keywords]},
                )
                session.add(result)
            await session.commit()
    except Exception as exc:
        logger.error("Failed to save analysis results: %s", exc)

    # Send formatted report
    formatted = format_comparison(report)
    await update.message.reply_text(formatted, parse_mode=ParseMode.HTML)

    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Cancel any conversation."""
    await update.message.reply_text("❌ Отменено.", reply_markup=ReplyKeyboardRemove())
    context.user_data.clear()
    return ConversationHandler.END


# ═══════════════════════════════════════════════════════
# Build handlers
# ═══════════════════════════════════════════════════════

def get_handlers() -> list:
    """Return all handlers to be registered on the Application."""
    add_source_conv = ConversationHandler(
        entry_points=[CommandHandler("add_source", add_source_start)],
        states={
            ADD_SOURCE_TYPE: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_source_type)],
            ADD_SOURCE_HANDLE: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_source_handle)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )

    compare_conv = ConversationHandler(
        entry_points=[CommandHandler("compare", compare_start)],
        states={
            COMPARE_SELECT_SOURCES: [
                CommandHandler("done", compare_select),
                MessageHandler(filters.TEXT & ~filters.COMMAND, compare_select),
            ],
            COMPARE_KEYWORDS: [MessageHandler(filters.TEXT & ~filters.COMMAND, compare_keywords)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )

    return [
        CommandHandler("start", cmd_start),
        CommandHandler("help", cmd_help),
        CommandHandler("my_sources", cmd_my_sources),
        add_source_conv,
        compare_conv,
    ]
