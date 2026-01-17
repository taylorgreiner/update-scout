"""Factory for selecting appropriate fetcher based on URL."""

from urllib.parse import urlparse

from src.fetchers.base import BaseFetcher
from src.fetchers.html import HTMLFetcher
from src.fetchers.rss import RSSFetcher


def get_fetcher(url: str) -> BaseFetcher:
    """Get the appropriate fetcher for a URL.

    Selects RSS fetcher for feed URLs, HTML fetcher for everything else.
    """
    parsed = urlparse(url)
    path = parsed.path.lower()

    # Check for common RSS/Atom feed patterns
    rss_patterns = [
        ".rss",
        ".xml",
        ".atom",
        "/feed",
        "/rss",
        "/atom",
        "/feeds/",
    ]

    for pattern in rss_patterns:
        if pattern in path:
            return RSSFetcher()

    # Check query parameters for feed indicators
    query = parsed.query.lower()
    if "format=rss" in query or "format=atom" in query:
        return RSSFetcher()

    # Default to HTML fetcher
    return HTMLFetcher()
