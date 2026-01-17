"""Integration tests for system API endpoints."""

import pytest
from httpx import AsyncClient

from src.core.models import Change, Monitor


@pytest.mark.asyncio
class TestSystemEndpoints:
    """Tests for /api system endpoints."""

    async def test_health_check(self, client: AsyncClient):
        """Test health check endpoint."""
        response = await client.get("/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data

    async def test_system_status_empty(self, client: AsyncClient):
        """Test system status with no data."""
        response = await client.get("/api/status")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "running"
        assert data["monitors_count"] == 0
        assert data["active_monitors"] == 0
        assert data["changes_count"] == 0
        assert data["unread_changes"] == 0
        assert "llm_provider" in data

    async def test_system_status_with_data(
        self,
        client: AsyncClient,
        sample_monitor: Monitor,
        sample_change: Change,
    ):
        """Test system status with monitors and changes."""
        response = await client.get("/api/status")
        assert response.status_code == 200
        data = response.json()
        assert data["monitors_count"] == 1
        assert data["active_monitors"] == 1
        assert data["changes_count"] == 1
        assert data["unread_changes"] == 1

    async def test_system_status_tracks_read_changes(
        self,
        client: AsyncClient,
        sample_change: Change,
    ):
        """Test that read changes are tracked correctly."""
        # Mark change as read
        await client.put(f"/api/changes/{sample_change.id}/read")

        response = await client.get("/api/status")
        data = response.json()
        assert data["changes_count"] == 1
        assert data["unread_changes"] == 0
