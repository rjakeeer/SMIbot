"""Application configuration — reads from .env via pydantic-settings."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ── Telegram Bot ──
    telegram_bot_token: str = ""

    # ── Telegram API (Telethon) ──
    telegram_api_id: int = 0
    telegram_api_hash: str = ""

    # ── Twitter / X (twikit) ──
    twitter_username: str = ""
    twitter_email: str = ""
    twitter_password: str = ""

    # ── Database ──
    database_url: str = "postgresql+asyncpg://smibot:smibot@localhost:5432/smibot"

    # ── NLP ──
    sentiment_model: str = "blanchefort/rubert-base-cased-sentiment"

    # ── Parsing defaults ──
    default_post_limit: int = 50


settings = Settings()
