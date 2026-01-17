"""Webhook notification sender."""

import logging

import httpx

from src.core.config import Settings
from src.core.models import Change, Monitor
from src.notifications.base import BaseNotifier

logger = logging.getLogger(__name__)


class WebhookNotifier(BaseNotifier):
    """Send notifications via HTTP webhook."""

    def __init__(self, webhook_url: str, timeout: int = 30):
        self.webhook_url = webhook_url
        self.timeout = timeout

    async def send(self, monitor: Monitor, change: Change) -> bool:
        """Send webhook notification about a detected change."""
        payload = {
            "event": "change_detected",
            "timestamp": change.detected_at.isoformat(),
            "monitor": {
                "id": monitor.id,
                "company_name": monitor.company_name,
                "product_name": monitor.product_name,
                "url": monitor.url,
                "user_email": monitor.user_email,
                "interest_description": monitor.interest_description,
            },
            "change": {
                "id": change.id,
                "summary": change.summary,
                "relevance_score": change.relevance_score,
                "detected_at": change.detected_at.isoformat(),
            },
        }

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.webhook_url,
                    json=payload,
                    timeout=self.timeout,
                    headers={
                        "Content-Type": "application/json",
                        "User-Agent": "UpdateScout/1.0",
                    },
                )
                response.raise_for_status()

            logger.info(f"Webhook notification sent to {self.webhook_url}")
            return True

        except httpx.HTTPStatusError as e:
            logger.error(
                f"Webhook returned error status {e.response.status_code}: {e.response.text}"
            )
            return False
        except Exception as e:
            logger.error(f"Failed to send webhook notification: {e}")
            return False
