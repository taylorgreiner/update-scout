"""Integration tests for changes API endpoints."""

import pytest
from httpx import AsyncClient

from src.core.models import Change, Monitor


@pytest.mark.asyncio
class TestChangesEndpoints:
    """Tests for /api/changes endpoints."""

    async def test_list_changes_empty(self, client: AsyncClient):
        """Test listing changes when none exist."""
        response = await client.get("/api/changes")
        assert response.status_code == 200
        data = response.json()
        assert data["changes"] == []
        assert data["total"] == 0
        assert data["page"] == 1

    async def test_list_changes(
        self, client: AsyncClient, sample_change: Change
    ):
        """Test listing changes."""
        response = await client.get("/api/changes")
        assert response.status_code == 200
        data = response.json()
        assert len(data["changes"]) == 1
        assert data["total"] == 1
        change = data["changes"][0]
        assert change["id"] == sample_change.id
        assert change["summary"] == sample_change.summary
        assert change["relevance_score"] == sample_change.relevance_score
        assert change["read"] is False

    async def test_list_changes_filter_by_monitor(
        self, client: AsyncClient, sample_change: Change, sample_monitor: Monitor
    ):
        """Test filtering changes by monitor ID."""
        response = await client.get(
            f"/api/changes?monitor_id={sample_monitor.id}"
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["changes"]) == 1

        # Filter by non-existent monitor
        response = await client.get("/api/changes?monitor_id=999")
        assert response.status_code == 200
        assert len(response.json()["changes"]) == 0

    async def test_list_changes_unread_only(
        self, client: AsyncClient, sample_change: Change
    ):
        """Test filtering for unread changes only."""
        response = await client.get("/api/changes?unread_only=true")
        assert response.status_code == 200
        assert len(response.json()["changes"]) == 1

    async def test_list_changes_pagination(
        self, client: AsyncClient, sample_monitor: Monitor, db_session
    ):
        """Test changes pagination."""
        # Create multiple changes
        for i in range(5):
            change = Change(
                monitor_id=sample_monitor.id,
                summary=f"Change {i}",
                relevance_score=0.8,
            )
            db_session.add(change)
        await db_session.commit()

        # Get first page
        response = await client.get("/api/changes?per_page=2&page=1")
        assert response.status_code == 200
        data = response.json()
        assert len(data["changes"]) == 2
        assert data["total"] == 5
        assert data["page"] == 1
        assert data["per_page"] == 2

        # Get second page
        response = await client.get("/api/changes?per_page=2&page=2")
        data = response.json()
        assert len(data["changes"]) == 2
        assert data["page"] == 2

    async def test_get_change(self, client: AsyncClient, sample_change: Change):
        """Test getting a specific change."""
        response = await client.get(f"/api/changes/{sample_change.id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == sample_change.id
        assert data["summary"] == sample_change.summary

    async def test_get_change_not_found(self, client: AsyncClient):
        """Test getting a non-existent change."""
        response = await client.get("/api/changes/999")
        assert response.status_code == 404

    async def test_mark_as_read(self, client: AsyncClient, sample_change: Change):
        """Test marking a change as read."""
        assert sample_change.read is False

        response = await client.put(f"/api/changes/{sample_change.id}/read")
        assert response.status_code == 200
        data = response.json()
        assert data["read"] is True

    async def test_mark_as_read_not_found(self, client: AsyncClient):
        """Test marking non-existent change as read."""
        response = await client.put("/api/changes/999/read")
        assert response.status_code == 404
