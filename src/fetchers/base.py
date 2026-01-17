"""Abstract base class for content fetchers."""

import hashlib
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional


@dataclass
class FetchResult:
    """Result of fetching content from a URL."""

    content: str
    content_hash: str
    fetched_at: datetime
    status: str  # success, error, timeout
    content_length: int
    error_message: Optional[str] = None


class BaseFetcher(ABC):
    """Abstract base class for content fetchers."""

    @abstractmethod
    async def fetch(self, url: str) -> FetchResult:
        """Fetch content from a URL."""
        pass

    def compute_hash(self, content: str) -> str:
        """Compute SHA-256 hash of normalized content."""
        normalized = self._normalize(content)
        return hashlib.sha256(normalized.encode("utf-8")).hexdigest()

    def _normalize(self, content: str) -> str:
        """Normalize content for consistent hashing.

        Removes dynamic elements that change on every page load.
        """
        # Remove extra whitespace
        content = " ".join(content.split())

        # Remove common timestamp patterns
        # ISO 8601 timestamps
        content = re.sub(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[^\s]*", "", content)
        # Common date formats
        content = re.sub(
            r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b", "", content
        )
        # Unix timestamps (10+ digits)
        content = re.sub(r"\b\d{10,13}\b", "", content)

        # Remove session/tracking tokens (common patterns)
        content = re.sub(r"[a-f0-9]{32,}", "", content, flags=re.IGNORECASE)

        # Normalize whitespace again after removals
        content = " ".join(content.split())

        return content

    def _create_result(
        self,
        content: str,
        status: str = "success",
        error_message: Optional[str] = None,
    ) -> FetchResult:
        """Helper to create a FetchResult."""
        return FetchResult(
            content=content,
            content_hash=self.compute_hash(content) if content else "",
            fetched_at=datetime.now(timezone.utc),
            status=status,
            content_length=len(content) if content else 0,
            error_message=error_message,
        )
