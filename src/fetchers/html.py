"""HTML page fetcher using httpx and BeautifulSoup."""

import httpx
from bs4 import BeautifulSoup

from src.fetchers.base import BaseFetcher, FetchResult


class HTMLFetcher(BaseFetcher):
    """Fetcher for HTML web pages."""

    def __init__(self, timeout: int = 30):
        self.timeout = timeout
        self.headers = {
            "User-Agent": "UpdateScout/1.0 (+https://github.com/updatescout/core)",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
        }

    async def fetch(self, url: str) -> FetchResult:
        """Fetch and parse HTML content from a URL."""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    url,
                    timeout=self.timeout,
                    headers=self.headers,
                    follow_redirects=True,
                )
                response.raise_for_status()

                # Parse HTML and extract content
                content = self._extract_content(response.text)
                return self._create_result(content, status="success")

        except httpx.TimeoutException:
            return self._create_result(
                "",
                status="timeout",
                error_message=f"Request timed out after {self.timeout}s",
            )
        except httpx.HTTPStatusError as e:
            return self._create_result(
                "",
                status="error",
                error_message=f"HTTP {e.response.status_code}: {e.response.reason_phrase}",
            )
        except Exception as e:
            return self._create_result(
                "",
                status="error",
                error_message=str(e),
            )

    def _extract_content(self, html: str) -> str:
        """Extract meaningful text content from HTML."""
        soup = BeautifulSoup(html, "lxml")

        # Remove elements that don't contain useful content
        for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
            tag.decompose()

        # Remove common non-content elements by class/id patterns
        for selector in [
            "[class*='cookie']",
            "[class*='popup']",
            "[class*='modal']",
            "[class*='advertisement']",
            "[class*='sidebar']",
            "[id*='cookie']",
            "[id*='popup']",
            "[id*='modal']",
            "[id*='advertisement']",
            "[id*='sidebar']",
        ]:
            for el in soup.select(selector):
                el.decompose()

        # Try to find main content area
        main_content = None
        for selector in ["main", "article", "[role='main']", ".content", "#content"]:
            main_content = soup.select_one(selector)
            if main_content:
                break

        # Fall back to body if no main content found
        if main_content is None:
            main_content = soup.body or soup

        # Get text content
        text = main_content.get_text(separator=" ", strip=True)

        return text
