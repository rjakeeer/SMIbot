import asyncio
from telethon import TelegramClient
from twikit import Twikit
from telegram import Update, Bot, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes, ConversationHandler, MessageHandler, filters
from transformers import pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
import logging
import os

# ---------- Настройки ----------
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_API_ID = int(os.getenv("TELEGRAM_API_ID", 0))
TELEGRAM_API_HASH = os.getenv("TELEGRAM_API_HASH")
TWITTER_USERNAME = os.getenv("TWITTER_USERNAME")
TWITTER_EMAIL = os.getenv("TWITTER_EMAIL")
TWITTER_PASSWORD = os.getenv("TWITTER_PASSWORD")

# ---------- Логирование ----------
logging.basicConfig(level=logging.INFO)

# ---------- Sentiment & Keywords ----------
sentiment_analyzer = pipeline("sentiment-analysis", model="blanchefort/rubert-base-cased-sentiment")
tfidf_vectorizer = TfidfVectorizer(max_features=10)

# ---------- Хранилище источников ----------
sources = []

# ---------- Telegram Parser ----------
tg_client = TelegramClient("session", TELEGRAM_API_ID, TELEGRAM_API_HASH)

async def fetch_telegram_messages(channel: str, limit: int = 50):
    await tg_client.start()
    entity = await tg_client.get_entity(channel)
    messages = await tg_client.get_messages(entity, limit=limit)
    return [msg.message for msg in messages if msg.message]

# ---------- Twitter Parser ----------
tw_client = Twikit(username=TWITTER_USERNAME, password=TWITTER_PASSWORD)

async def fetch_twitter_messages(username: str, limit: int = 50):
    posts = tw_client.posts(username, limit=limit)
    return [p["content"] for p in posts if "content" in p]

# ---------- Анализ ----------
def analyze_sentiment(texts):
    results = sentiment_analyzer(texts)
    return [r["label"] + f" ({r['score']:.2f})" for r in results]

def extract_keywords(texts):
    tfidf_matrix = tfidf_vectorizer.fit_transform(texts)
    feature_names = tfidf_vectorizer.get_feature_names_out()
    return feature_names

def compare_sources(messages_dict):
    comparison = {}
    for src, msgs in messages_dict.items():
        comparison[src] = {
            "sentiment": analyze_sentiment(msgs),
            "keywords": extract_keywords(msgs)
        }
    return comparison

# ---------- Телеграм Бот ----------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Привет! Я SMIbot. Добавь источники через /add_source и сравни их через /compare."
    )

async def add_source(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Отправь ссылку на Telegram канал или Twitter/X аккаунт:")
    return 1

async def receive_source(update: Update, context: ContextTypes.DEFAULT_TYPE):
    source = update.message.text.strip()
    sources.append(source)
    await update.message.reply_text(f"Источник '{source}' добавлен!")
    return ConversationHandler.END

async def list_sources(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not sources:
        await update.message.reply_text("Источники пока не добавлены.")
    else:
        await update.message.reply_text("Список источников:\n" + "\n".join(sources))

async def compare(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if len(sources) < 2:
        await update.message.reply_text("Добавьте хотя бы два источника для сравнения.")
        return
    await update.message.reply_text("Сбор сообщений и анализ... ⏳")
    messages_dict = {}
    for src in sources:
        if src.startswith("@") or "t.me" in src:
            messages_dict[src] = await fetch_telegram_messages(src)
        else:
            messages_dict[src] = await fetch_twitter_messages(src)
    results = compare_sources(messages_dict)
    text = ""
    for src, res in results.items():
        text += f"\nИсточник: {src}\n"
        text += "Sentiment: " + ", ".join(res["sentiment"]) + "\n"
        text += "Keywords: " + ", ".join(res["keywords"]) + "\n"
    await update.message.reply_text(text)

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Отмена.")
    return ConversationHandler.END

# ---------- Main ----------
async def start_bot():
    application = ApplicationBuilder().token(TELEGRAM_BOT_TOKEN).build()

    conv_handler = ConversationHandler(
        entry_points=[CommandHandler("add_source", add_source)],
        states={1: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_source)]},
        fallbacks=[CommandHandler("cancel", cancel)]
    )

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("my_sources", list_sources))
    application.add_handler(CommandHandler("compare", compare))
    application.add_handler(CommandHandler("cancel", cancel))
    application.add_handler(conv_handler)

    await application.start()
    logging.info("SMIbot запущен!")
    await application.updater.start_polling()
    await tg_client.disconnect()

if __name__ == "__main__":
    asyncio.run(start_bot())
