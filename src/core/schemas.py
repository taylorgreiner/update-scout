"""Pydantic schemas for request/response validation."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, HttpUrl


# Monitor schemas
class MonitorBase(BaseModel):
    """Base monitor schema with common fields."""

    user_email: EmailStr
    company_name: str = Field(..., min_length=1, max_length=255)
    product_name: str = Field(..., min_length=1, max_length=255)
    url: HttpUrl
    interest_description: str = Field(..., min_length=10)


class MonitorCreate(MonitorBase):
    """Schema for creating a monitor."""

    pass


class MonitorUpdate(BaseModel):
    """Schema for updating a monitor (all fields optional)."""

    user_email: Optional[EmailStr] = None
    company_name: Optional[str] = Field(None, min_length=1, max_length=255)
    product_name: Optional[str] = Field(None, min_length=1, max_length=255)
    url: Optional[HttpUrl] = None
    interest_description: Optional[str] = Field(None, min_length=10)
    active: Optional[bool] = None


class MonitorResponse(BaseModel):
    """Schema for monitor responses."""

    id: int
    user_email: str
    company_name: str
    product_name: str
    url: str
    interest_description: str
    last_checked: Optional[datetime]
    active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Change schemas
class ChangeResponse(BaseModel):
    """Schema for change responses."""

    id: int
    monitor_id: int
    company_name: str
    product_name: str
    summary: str
    relevance_score: float
    detected_at: datetime
    read: bool

    model_config = ConfigDict(from_attributes=True)


class PaginatedChanges(BaseModel):
    """Paginated list of changes."""

    changes: list[ChangeResponse]
    total: int
    page: int
    per_page: int


# System schemas
class HealthResponse(BaseModel):
    """Health check response."""

    status: str
    timestamp: datetime


class SystemStatus(BaseModel):
    """System status response."""

    status: str
    monitors_count: int
    active_monitors: int
    changes_count: int
    unread_changes: int
    llm_provider: str
    last_check: Optional[datetime]


class CheckResult(BaseModel):
    """Result of a manual check trigger."""

    monitor_id: int
    status: str
    message: str
    change_detected: bool
    change_id: Optional[int] = None
