"""Notification service that orchestrates all notifiers."""

import logging

from src.core.config import Settings
from src.core.models import Change, Monitor
from src.notifications.base import BaseNotifier
from src.notifications.email import EmailNotifier
from src.notifications.webhook import WebhookNotifier

logger = logging.getLogger(__name__)


class NotificationService:
    """Orchestrates sending notifications through all configured channels."""

    def __init__(self, settings: Settings):
        self.notifiers: list[BaseNotifier] = []

        # Add email notifier if SMTP is configured
        if settings.smtp_host and settings.smtp_user and settings.smtp_password:
            self.notifiers.append(EmailNotifier(settings))
            logger.info("Email notifications enabled")

        # Add webhook notifier if URL is configured
        if settings.webhook_url:
            self.notifiers.append(
                WebhookNotifier(
                    webhook_url=settings.webhook_url,
                    timeout=settings.webhook_timeout,
                )
            )
            logger.info("Webhook notifications enabled")

        if not self.notifiers:
            logger.warning(
                "No notification channels configured. "
                "Set SMTP_* or WEBHOOK_URL environment variables to enable notifications."
            )

    async def notify(self, monitor: Monitor, change: Change) -> dict[str, bool]:
        """Send notifications through all configured channels.

        Args:
            monitor: The monitor that detected the change
            change: The detected change

        Returns:
            Dict mapping notifier type to success status
        """
        results: dict[str, bool] = {}

        for notifier in self.notifiers:
            notifier_name = notifier.__class__.__name__
            try:
                success = await notifier.send(monitor, change)
                results[notifier_name] = success
            except Exception as e:
                logger.exception(f"Error in {notifier_name}: {e}")
                results[notifier_name] = False

        return results
