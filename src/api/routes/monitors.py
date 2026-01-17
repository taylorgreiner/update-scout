"""Monitor CRUD endpoints."""

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_db
from src.core.models import Monitor
from src.core.schemas import CheckResult, MonitorCreate, MonitorResponse, MonitorUpdate

router = APIRouter(prefix="/api/monitors", tags=["monitors"])


@router.post("/", response_model=MonitorResponse, status_code=201)
async def create_monitor(
    monitor: MonitorCreate,
    db: AsyncSession = Depends(get_db),
) -> Monitor:
    """Create a new monitor."""
    db_monitor = Monitor(
        user_email=monitor.user_email,
        company_name=monitor.company_name,
        product_name=monitor.product_name,
        url=str(monitor.url),
        interest_description=monitor.interest_description,
    )
    db.add(db_monitor)
    await db.flush()
    await db.refresh(db_monitor)
    return db_monitor


@router.get("/", response_model=list[MonitorResponse])
async def list_monitors(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    active_only: bool = Query(False),
    db: AsyncSession = Depends(get_db),
) -> list[Monitor]:
    """List all monitors with pagination."""
    query = select(Monitor).offset(skip).limit(limit)
    if active_only:
        query = query.where(Monitor.active == True)  # noqa: E712
    query = query.order_by(Monitor.created_at.desc())
    result = await db.execute(query)
    return list(result.scalars().all())


@router.get("/{monitor_id}", response_model=MonitorResponse)
async def get_monitor(
    monitor_id: int,
    db: AsyncSession = Depends(get_db),
) -> Monitor:
    """Get a specific monitor by ID."""
    result = await db.execute(select(Monitor).where(Monitor.id == monitor_id))
    monitor = result.scalar_one_or_none()
    if not monitor:
        raise HTTPException(status_code=404, detail="Monitor not found")
    return monitor


@router.put("/{monitor_id}", response_model=MonitorResponse)
async def update_monitor(
    monitor_id: int,
    update: MonitorUpdate,
    db: AsyncSession = Depends(get_db),
) -> Monitor:
    """Update a monitor."""
    result = await db.execute(select(Monitor).where(Monitor.id == monitor_id))
    monitor = result.scalar_one_or_none()
    if not monitor:
        raise HTTPException(status_code=404, detail="Monitor not found")

    update_data = update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if field == "url" and value is not None:
            value = str(value)
        setattr(monitor, field, value)

    await db.flush()
    await db.refresh(monitor)
    return monitor


@router.delete("/{monitor_id}", status_code=204)
async def delete_monitor(
    monitor_id: int,
    db: AsyncSession = Depends(get_db),
) -> None:
    """Delete a monitor."""
    result = await db.execute(select(Monitor).where(Monitor.id == monitor_id))
    monitor = result.scalar_one_or_none()
    if not monitor:
        raise HTTPException(status_code=404, detail="Monitor not found")
    await db.delete(monitor)


@router.post("/{monitor_id}/check", response_model=CheckResult)
async def trigger_check(
    monitor_id: int,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
) -> CheckResult:
    """Manually trigger a check for a specific monitor."""
    result = await db.execute(select(Monitor).where(Monitor.id == monitor_id))
    monitor = result.scalar_one_or_none()
    if not monitor:
        raise HTTPException(status_code=404, detail="Monitor not found")

    # Import here to avoid circular imports
    from src.monitoring.checker import check_monitor_task

    # Run check in background
    background_tasks.add_task(check_monitor_task, monitor_id)

    return CheckResult(
        monitor_id=monitor_id,
        status="queued",
        message="Check has been queued and will run in the background",
        change_detected=False,
    )
