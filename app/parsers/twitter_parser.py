"""Twitter/X parser — scrapes tweets using twikit (free, no API key)."""

from __future__ import annotations

import logging
import os
from datetime import datetime, timezone

from twikit import Client as TwikitClient

from app.config import settings
from app.parsers.base import BaseParser, PostData

logger = logging.getLogger(__name__)

COOKIES_FILE = "twikit_cookies.json"


class TwitterParser(BaseParser):
    """Fetches tweets using twikit (free scraper, session-cookie based)."""

    def __init__(self) -> None:
        self._client: TwikitClient | None = None
        self._logged_in: bool = False

    async def _ensure_client(self) -> TwikitClient:
        if self._client is None:
            self._client = TwikitClient("ru")

        if not self._logged_in:
            # Try to load saved cookies first
            if os.path.exists(COOKIES_FILE):
                try:
                    self._client.load_cookies(COOKIES_FILE)
                    self._logged_in = True
                    logger.info("Loaded Twitter session from cookies file")
                    return self._client
                except Exception:
                    logger.warning("Saved cookies invalid, re-authenticating…")

            # Authenticate with credentials
            try:
                await self._client.login(
                    auth_info_1=settings.twitter_username,
                    auth_info_2=settings.twitter_email,
                    password=settings.twitter_password,
                )
                self._client.save_cookies(COOKIES_FILE)
                self._logged_in = True
                logger.info("Logged into Twitter/X as @%s", settings.twitter_username)
            except Exception as exc:
                logger.error("Twitter login failed: %s", exc)
                raise

        return self._client

    async def fetch_posts(
        self,
        handle: str,
        keywords: list[str] | None = None,
        limit: int = 50,
    ) -> list[PostData]:
        client = await self._ensure_client()

        # Build search query: tweets from user + keywords
        query_parts = [f"from:{handle}"]
        if keywords:
            kw_query = " OR ".join(keywords)
            query_parts.append(f"({kw_query})")
        query = " ".join(query_parts)

        try:
            search_result = await client.search_tweet(query, product="Latest", count=limit)
        except Exception as exc:
            logger.error("Twitter search failed for '%s': %s", handle, exc)
            return []

        results: list[PostData] = []
        for tweet in search_result:
            text = tweet.text or ""
            if not text.strip():
                continue

            published = None
            if tweet.created_at:
                try:
                    published = datetime.strptime(
                        tweet.created_at, "%a %b %d %H:%M:%S %z %Y"
                    )
                except (ValueError, TypeError):
                    published = datetime.now(timezone.utc)

            results.append(
                PostData(
                    text=text,
                    published_at=published,
                    author=handle,
                    url=f"https://x.com/{handle}/status/{tweet.id}",
                    raw={"tweet_id": tweet.id},
                )
            )
            if len(results) >= limit:
                break

        logger.info("Fetched %d tweets from @%s", len(results), handle)
        return results
