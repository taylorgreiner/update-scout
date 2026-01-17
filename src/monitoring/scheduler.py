"""APScheduler configuration for background monitoring."""

import logging
from functools import lru_cache

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from src.core.config import get_settings

logger = logging.getLogger(__name__)


@lru_cache
def get_scheduler() -> AsyncIOScheduler:
    """Get the configured scheduler instance.

    Returns a cached singleton scheduler.
    """
    settings = get_settings()

    scheduler = AsyncIOScheduler(
        timezone="UTC",
        job_defaults={
            "coalesce": True,  # Combine missed runs into one
            "max_instances": 1,  # Only one instance of each job at a time
            "misfire_grace_time": 3600,  # Allow 1 hour grace for missed jobs
        },
    )

    # Import here to avoid circular imports
    from src.monitoring.checker import check_all_monitors

    # Add the main monitoring job
    scheduler.add_job(
        check_all_monitors,
        trigger=IntervalTrigger(hours=settings.check_interval_hours),
        id="check_all_monitors",
        name="Check all active monitors",
        replace_existing=True,
    )

    logger.info(
        f"Scheduler configured with {settings.check_interval_hours}h check interval"
    )

    return scheduler
