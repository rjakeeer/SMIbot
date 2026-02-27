"""Abstract base class for all source parsers."""

from __future__ import annotations

import abc
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class PostData:
    """Unified representation of a single post from any source."""

    text: str
    published_at: datetime | None = None
    author: str = ""
    url: str = ""
    raw: dict = field(default_factory=dict)


class BaseParser(abc.ABC):
    """Interface every source parser must implement."""

    @abc.abstractmethod
    async def fetch_posts(
        self,
        handle: str,
        keywords: list[str] | None = None,
        limit: int = 50,
    ) -> list[PostData]:
        """Fetch recent posts from *handle*, optionally filtered by *keywords*.

        Args:
            handle: channel username or Twitter handle (without @).
            keywords: if provided, keep only posts containing at least one keyword.
            limit: max number of posts to return.

        Returns:
            List of PostData objects.
        """

    @staticmethod
    def _matches_keywords(text: str, keywords: list[str] | None) -> bool:
        """Return True if text contains at least one keyword (case-insensitive)."""
        if not keywords:
            return True
        text_lower = text.lower()
        return any(kw.lower() in text_lower for kw in keywords)
