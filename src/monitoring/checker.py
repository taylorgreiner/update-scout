"""Change detection logic."""

import logging
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.config import get_settings
from src.core.database import async_session
from src.core.models import Change, Monitor, Snapshot
from src.fetchers.factory import get_fetcher
from src.llm.factory import get_llm_provider
from src.notifications.service import NotificationService

logger = logging.getLogger(__name__)


class ChangeChecker:
    """Checks monitors for changes and creates change records."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.settings = get_settings()
        self.llm_provider = get_llm_provider(self.settings)
        self.notifier = NotificationService(self.settings)

    async def check_monitor(self, monitor: Monitor) -> Optional[Change]:
        """Check a single monitor for changes.

        Returns:
            Change object if relevant changes detected, None otherwise
        """
        logger.info(f"Checking monitor {monitor.id}: {monitor.company_name} {monitor.product_name}")

        # 1. Fetch current content
        fetcher = get_fetcher(monitor.url)
        result = await fetcher.fetch(monitor.url)

        if result.status != "success":
            logger.warning(
                f"Failed to fetch {monitor.url}: {result.status} - {result.error_message}"
            )
            # Store failed snapshot for tracking
            await self._store_snapshot(
                monitor.id,
                result.content_hash,
                result.content_length,
                result.status,
                result.error_message,
            )
            return None

        # 2. Get last successful snapshot
        last_snapshot = await self._get_last_snapshot(monitor.id)

        # 3. Compare hashes (quick check)
        if last_snapshot and last_snapshot.content_hash == result.content_hash:
            logger.debug(f"No change detected for monitor {monitor.id} (hash match)")
            # Update last_checked time
            monitor.last_checked = datetime.now(timezone.utc)
            return None

        # 4. Store new snapshot
        await self._store_snapshot(
            monitor.id,
            result.content_hash,
            result.content_length,
            result.status,
        )

        # 5. If first snapshot, no comparison needed
        if not last_snapshot:
            logger.info(f"First snapshot for monitor {monitor.id}, no comparison")
            monitor.last_checked = datetime.now(timezone.utc)
            return None

        # 6. Content changed - use LLM to analyze
        logger.info(f"Content changed for monitor {monitor.id}, analyzing with LLM")

        # We need to refetch to get content for LLM (we only store hashes)
        # Fetch old content using a cached/stored approach in production
        # For now, we'll compare new content against interest description
        old_fetcher = get_fetcher(monitor.url)
        # In a real system, you might store the last N content versions
        # For simplicity, we'll analyze the new content against interests

        analysis = await self.llm_provider.analyze_changes(
            old_content="[Previous version - content changed]",
            new_content=result.content,
            interest_description=monitor.interest_description,
            company_name=monitor.company_name,
            product_name=monitor.product_name,
        )

        # 7. Update last_checked
        monitor.last_checked = datetime.now(timezone.utc)

        # 8. If relevant, create Change record
        if analysis.has_relevant_changes and analysis.relevance_score >= 0.5:
            change = Change(
                monitor_id=monitor.id,
                summary=analysis.summary,
                relevance_score=analysis.relevance_score,
            )
            self.db.add(change)
            await self.db.flush()
            await self.db.refresh(change)

            logger.info(
                f"Change detected for monitor {monitor.id}: {analysis.summary[:100]}"
            )

            # 9. Send notifications
            await self.notifier.notify(monitor, change)

            return change

        logger.debug(
            f"Changes not relevant for monitor {monitor.id} (score: {analysis.relevance_score})"
        )
        return None

    async def _get_last_snapshot(self, monitor_id: int) -> Optional[Snapshot]:
        """Get the most recent successful snapshot for a monitor."""
        result = await self.db.execute(
            select(Snapshot)
            .where(Snapshot.monitor_id == monitor_id)
            .where(Snapshot.fetch_status == "success")
            .order_by(Snapshot.fetched_at.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def _store_snapshot(
        self,
        monitor_id: int,
        content_hash: str,
        content_length: int,
        status: str,
        error_message: Optional[str] = None,
    ) -> Snapshot:
        """Store a new snapshot."""
        snapshot = Snapshot(
            monitor_id=monitor_id,
            content_hash=content_hash,
            content_length=content_length,
            fetch_status=status,
            error_message=error_message,
        )
        self.db.add(snapshot)
        await self.db.flush()
        return snapshot


async def check_all_monitors() -> None:
    """Check all active monitors for changes.

    This is the main function called by the scheduler.
    """
    logger.info("Starting scheduled check of all monitors")

    async with async_session() as db:
        # Get all active monitors
        result = await db.execute(
            select(Monitor).where(Monitor.active == True)  # noqa: E712
        )
        monitors = result.scalars().all()

        logger.info(f"Found {len(monitors)} active monitors to check")

        checker = ChangeChecker(db)

        for monitor in monitors:
            try:
                await checker.check_monitor(monitor)
                await db.commit()
            except Exception as e:
                logger.exception(f"Error checking monitor {monitor.id}: {e}")
                await db.rollback()

    logger.info("Completed scheduled check of all monitors")


async def check_monitor_task(monitor_id: int) -> Optional[Change]:
    """Background task to check a single monitor.

    Used for manual trigger endpoint.
    """
    logger.info(f"Manual check triggered for monitor {monitor_id}")

    async with async_session() as db:
        result = await db.execute(select(Monitor).where(Monitor.id == monitor_id))
        monitor = result.scalar_one_or_none()

        if not monitor:
            logger.warning(f"Monitor {monitor_id} not found")
            return None

        checker = ChangeChecker(db)
        change = await checker.check_monitor(monitor)
        await db.commit()
        return change
