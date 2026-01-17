"""System endpoints: health check and status."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_app_settings, get_db
from src.core.config import Settings
from src.core.models import Change, Monitor
from src.core.schemas import HealthResponse, SystemStatus

router = APIRouter(prefix="/api", tags=["system"])


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Health check endpoint."""
    return HealthResponse(
        status="healthy",
        timestamp=datetime.now(timezone.utc),
    )


@router.get("/status", response_model=SystemStatus)
async def system_status(
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> SystemStatus:
    """Get system status including monitor and change counts."""
    # Get monitor counts
    monitors_result = await db.execute(select(func.count(Monitor.id)))
    monitors_count = monitors_result.scalar() or 0

    active_result = await db.execute(
        select(func.count(Monitor.id)).where(Monitor.active == True)  # noqa: E712
    )
    active_monitors = active_result.scalar() or 0

    # Get change counts
    changes_result = await db.execute(select(func.count(Change.id)))
    changes_count = changes_result.scalar() or 0

    unread_result = await db.execute(
        select(func.count(Change.id)).where(Change.read == False)  # noqa: E712
    )
    unread_changes = unread_result.scalar() or 0

    # Get last check time
    last_check_result = await db.execute(
        select(Monitor.last_checked)
        .where(Monitor.last_checked.isnot(None))
        .order_by(Monitor.last_checked.desc())
        .limit(1)
    )
    last_check = last_check_result.scalar()

    return SystemStatus(
        status="running",
        monitors_count=monitors_count,
        active_monitors=active_monitors,
        changes_count=changes_count,
        unread_changes=unread_changes,
        llm_provider=settings.llm_provider,
        last_check=last_check,
    )
