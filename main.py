"""SMIbot — entry point."""

import asyncio
import logging
import sys

from telegram.ext import ApplicationBuilder

from app.bot.handlers import get_handlers
from app.config import settings
from app.database.session import init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(name)-25s | %(levelname)-7s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("smibot")


async def post_init(application) -> None:
    """Run after the Application is initialized but before polling starts."""
    logger.info("Initializing database…")
    await init_db()
    logger.info("Database ready ✓")


def main() -> None:
    if not settings.telegram_bot_token:
        logger.error("TELEGRAM_BOT_TOKEN is not set. Copy .env.example → .env and fill it in.")
        sys.exit(1)

    logger.info("Starting SMIbot…")

    app = (
        ApplicationBuilder()
        .token(settings.telegram_bot_token)
        .post_init(post_init)
        .build()
    )

    # Register all handlers
    for handler in get_handlers():
        app.add_handler(handler)

    logger.info("Bot is polling for updates…")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
