"""RSS/Atom feed fetcher using feedparser."""

import asyncio
from functools import partial

import feedparser

from src.fetchers.base import BaseFetcher, FetchResult


class RSSFetcher(BaseFetcher):
    """Fetcher for RSS and Atom feeds."""

    def __init__(self, max_entries: int = 50):
        self.max_entries = max_entries

    async def fetch(self, url: str) -> FetchResult:
        """Fetch and parse RSS/Atom feed content."""
        try:
            # feedparser is synchronous, run in thread pool
            loop = asyncio.get_event_loop()
            feed = await loop.run_in_executor(
                None, partial(feedparser.parse, url)
            )

            if feed.bozo and not feed.entries:
                # Feed parsing failed completely
                error_msg = str(feed.bozo_exception) if feed.bozo_exception else "Unknown feed error"
                return self._create_result(
                    "",
                    status="error",
                    error_message=f"Feed parsing error: {error_msg}",
                )

            # Extract content from feed entries
            content = self._extract_content(feed)
            return self._create_result(content, status="success")

        except Exception as e:
            return self._create_result(
                "",
                status="error",
                error_message=str(e),
            )

    def _extract_content(self, feed) -> str:
        """Extract text content from feed entries."""
        parts = []

        # Add feed title and description
        if feed.feed.get("title"):
            parts.append(f"Feed: {feed.feed.title}")
        if feed.feed.get("description"):
            parts.append(feed.feed.description)

        # Process entries (limit to max_entries)
        for entry in feed.entries[: self.max_entries]:
            entry_parts = []

            if entry.get("title"):
                entry_parts.append(entry.title)

            # Get content from various fields
            content = ""
            if entry.get("content"):
                content = entry.content[0].get("value", "")
            elif entry.get("summary"):
                content = entry.summary
            elif entry.get("description"):
                content = entry.description

            if content:
                # Strip HTML tags from content
                from bs4 import BeautifulSoup

                soup = BeautifulSoup(content, "lxml")
                text = soup.get_text(separator=" ", strip=True)
                entry_parts.append(text)

            if entry_parts:
                parts.append(" | ".join(entry_parts))

        return "\n\n".join(parts)
