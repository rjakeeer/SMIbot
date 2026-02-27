"""Telegram channel parser — reads public channels using Telethon."""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from telethon import TelegramClient
from telethon.tl.functions.messages import GetHistoryRequest

from app.config import settings
from app.parsers.base import BaseParser, PostData

logger = logging.getLogger(__name__)


class TelegramParser(BaseParser):
    """Fetches messages from public Telegram channels via Telethon."""

    def __init__(self) -> None:
        self._client: TelegramClient | None = None

    async def _ensure_client(self) -> TelegramClient:
        if self._client is None:
            self._client = TelegramClient(
                "smibot_session",
                settings.telegram_api_id,
                settings.telegram_api_hash,
            )
            await self._client.start()
        return self._client

    async def fetch_posts(
        self,
        handle: str,
        keywords: list[str] | None = None,
        limit: int = 50,
    ) -> list[PostData]:
        client = await self._ensure_client()

        try:
            entity = await client.get_entity(handle)
        except Exception as exc:
            logger.error("Cannot resolve Telegram channel '%s': %s", handle, exc)
            return []

        # Fetch more than needed so we can filter by keywords
        fetch_limit = limit * 3 if keywords else limit

        try:
            history = await client(
                GetHistoryRequest(
                    peer=entity,
                    limit=fetch_limit,
                    offset_date=None,
                    offset_id=0,
                    max_id=0,
                    min_id=0,
                    add_offset=0,
                    hash=0,
                )
            )
        except Exception as exc:
            logger.error("Failed to fetch history for '%s': %s", handle, exc)
            return []

        results: list[PostData] = []
        for msg in history.messages:
            text = msg.message or ""
            if not text.strip():
                continue
            if not self._matches_keywords(text, keywords):
                continue

            published = msg.date
            if published and published.tzinfo is None:
                published = published.replace(tzinfo=timezone.utc)

            results.append(
                PostData(
                    text=text,
                    published_at=published,
                    author=handle,
                    url=f"https://t.me/{handle}/{msg.id}",
                    raw={"message_id": msg.id},
                )
            )
            if len(results) >= limit:
                break

        logger.info("Fetched %d posts from Telegram channel '%s'", len(results), handle)
        return results

    async def close(self) -> None:
        if self._client:
            await self._client.disconnect()
            self._client = None
