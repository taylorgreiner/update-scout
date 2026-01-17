"""Abstract base class for notifiers."""

from abc import ABC, abstractmethod

from src.core.models import Change, Monitor


class BaseNotifier(ABC):
    """Abstract base class for notification providers."""

    @abstractmethod
    async def send(self, monitor: Monitor, change: Change) -> bool:
        """Send a notification about a detected change.

        Args:
            monitor: The monitor that detected the change
            change: The detected change

        Returns:
            True if notification was sent successfully, False otherwise
        """
        pass
