"""Changes endpoints."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from src.api.dependencies import get_db
from src.core.models import Change, Monitor
from src.core.schemas import ChangeResponse, PaginatedChanges

router = APIRouter(prefix="/api/changes", tags=["changes"])


@router.get("/", response_model=PaginatedChanges)
async def list_changes(
    monitor_id: Optional[int] = None,
    unread_only: bool = Query(False),
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
) -> PaginatedChanges:
    """List detected changes with filtering and pagination."""
    # Build base query
    query = select(Change).options(joinedload(Change.monitor))

    # Apply filters
    if monitor_id is not None:
        query = query.where(Change.monitor_id == monitor_id)
    if unread_only:
        query = query.where(Change.read == False)  # noqa: E712

    # Get total count
    count_query = select(func.count(Change.id))
    if monitor_id is not None:
        count_query = count_query.where(Change.monitor_id == monitor_id)
    if unread_only:
        count_query = count_query.where(Change.read == False)  # noqa: E712
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # Apply pagination and ordering
    offset = (page - 1) * per_page
    query = query.order_by(Change.detected_at.desc()).offset(offset).limit(per_page)

    result = await db.execute(query)
    changes = result.scalars().all()

    # Build response with denormalized company/product names
    change_responses = [
        ChangeResponse(
            id=change.id,
            monitor_id=change.monitor_id,
            company_name=change.monitor.company_name,
            product_name=change.monitor.product_name,
            summary=change.summary,
            relevance_score=change.relevance_score,
            detected_at=change.detected_at,
            read=change.read,
        )
        for change in changes
    ]

    return PaginatedChanges(
        changes=change_responses,
        total=total,
        page=page,
        per_page=per_page,
    )


@router.get("/{change_id}", response_model=ChangeResponse)
async def get_change(
    change_id: int,
    db: AsyncSession = Depends(get_db),
) -> ChangeResponse:
    """Get a specific change by ID."""
    result = await db.execute(
        select(Change)
        .options(joinedload(Change.monitor))
        .where(Change.id == change_id)
    )
    change = result.scalar_one_or_none()
    if not change:
        raise HTTPException(status_code=404, detail="Change not found")

    return ChangeResponse(
        id=change.id,
        monitor_id=change.monitor_id,
        company_name=change.monitor.company_name,
        product_name=change.monitor.product_name,
        summary=change.summary,
        relevance_score=change.relevance_score,
        detected_at=change.detected_at,
        read=change.read,
    )


@router.put("/{change_id}/read", response_model=ChangeResponse)
async def mark_as_read(
    change_id: int,
    db: AsyncSession = Depends(get_db),
) -> ChangeResponse:
    """Mark a change as read."""
    result = await db.execute(
        select(Change)
        .options(joinedload(Change.monitor))
        .where(Change.id == change_id)
    )
    change = result.scalar_one_or_none()
    if not change:
        raise HTTPException(status_code=404, detail="Change not found")

    change.read = True
    await db.flush()
    await db.refresh(change)

    return ChangeResponse(
        id=change.id,
        monitor_id=change.monitor_id,
        company_name=change.monitor.company_name,
        product_name=change.monitor.product_name,
        summary=change.summary,
        relevance_score=change.relevance_score,
        detected_at=change.detected_at,
        read=change.read,
    )
