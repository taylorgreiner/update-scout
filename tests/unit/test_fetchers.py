"""Unit tests for content fetchers."""

import pytest

from src.fetchers.base import BaseFetcher
from src.fetchers.factory import get_fetcher
from src.fetchers.html import HTMLFetcher
from src.fetchers.rss import RSSFetcher


class TestBaseFetcher:
    """Tests for BaseFetcher hash computation."""

    def test_hash_consistency(self):
        """Test that same content produces same hash."""
        fetcher = HTMLFetcher()
        content = "Test content for hashing"
        hash1 = fetcher.compute_hash(content)
        hash2 = fetcher.compute_hash(content)
        assert hash1 == hash2
        assert len(hash1) == 64  # SHA-256 produces 64 hex chars

    def test_hash_different_content(self):
        """Test that different content produces different hashes."""
        fetcher = HTMLFetcher()
        hash1 = fetcher.compute_hash("Content A")
        hash2 = fetcher.compute_hash("Content B")
        assert hash1 != hash2

    def test_normalization_whitespace(self):
        """Test that whitespace is normalized."""
        fetcher = HTMLFetcher()
        hash1 = fetcher.compute_hash("Hello   World")
        hash2 = fetcher.compute_hash("Hello World")
        assert hash1 == hash2

    def test_normalization_removes_timestamps(self):
        """Test that timestamps are removed during normalization."""
        fetcher = HTMLFetcher()
        content1 = "Updated 2024-01-15T10:30:00Z"
        content2 = "Updated 2024-01-16T14:00:00Z"
        hash1 = fetcher.compute_hash(content1)
        hash2 = fetcher.compute_hash(content2)
        assert hash1 == hash2


class TestFetcherFactory:
    """Tests for fetcher factory."""

    def test_html_fetcher_default(self):
        """Test that HTML fetcher is default."""
        fetcher = get_fetcher("https://example.com/releases")
        assert isinstance(fetcher, HTMLFetcher)

    def test_rss_fetcher_by_extension(self):
        """Test RSS fetcher selection by file extension."""
        fetcher = get_fetcher("https://example.com/feed.rss")
        assert isinstance(fetcher, RSSFetcher)

        fetcher = get_fetcher("https://example.com/feed.xml")
        assert isinstance(fetcher, RSSFetcher)

        fetcher = get_fetcher("https://example.com/feed.atom")
        assert isinstance(fetcher, RSSFetcher)

    def test_rss_fetcher_by_path(self):
        """Test RSS fetcher selection by path pattern."""
        fetcher = get_fetcher("https://example.com/blog/feed")
        assert isinstance(fetcher, RSSFetcher)

        fetcher = get_fetcher("https://example.com/rss/updates")
        assert isinstance(fetcher, RSSFetcher)

    def test_rss_fetcher_by_query(self):
        """Test RSS fetcher selection by query parameter."""
        fetcher = get_fetcher("https://example.com/export?format=rss")
        assert isinstance(fetcher, RSSFetcher)


class TestHTMLFetcher:
    """Tests for HTML fetcher content extraction."""

    def test_extract_content_removes_scripts(self):
        """Test that scripts are removed."""
        fetcher = HTMLFetcher()
        html = """
        <html>
        <body>
            <script>alert('test')</script>
            <p>Content here</p>
        </body>
        </html>
        """
        content = fetcher._extract_content(html)
        assert "alert" not in content
        assert "Content here" in content

    def test_extract_content_removes_styles(self):
        """Test that styles are removed."""
        fetcher = HTMLFetcher()
        html = """
        <html>
        <head><style>body { color: red; }</style></head>
        <body><p>Content here</p></body>
        </html>
        """
        content = fetcher._extract_content(html)
        assert "color: red" not in content
        assert "Content here" in content

    def test_extract_content_finds_main(self):
        """Test that main content area is found."""
        fetcher = HTMLFetcher()
        html = """
        <html>
        <body>
            <nav>Navigation</nav>
            <main><p>Main content</p></main>
            <footer>Footer</footer>
        </body>
        </html>
        """
        content = fetcher._extract_content(html)
        assert "Main content" in content
