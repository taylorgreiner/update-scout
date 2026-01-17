"""Integration tests for monitor API endpoints."""

import pytest
from httpx import AsyncClient

from src.core.models import Monitor


@pytest.mark.asyncio
class TestMonitorEndpoints:
    """Tests for /api/monitors endpoints."""

    async def test_create_monitor(self, client: AsyncClient):
        """Test creating a new monitor."""
        response = await client.post(
            "/api/monitors",
            json={
                "user_email": "test@example.com",
                "company_name": "Acme",
                "product_name": "Widget",
                "url": "https://acme.com/releases",
                "interest_description": "Security updates and patches",
            },
        )
        assert response.status_code == 201
        data = response.json()
        assert data["id"] == 1
        assert data["user_email"] == "test@example.com"
        assert data["company_name"] == "Acme"
        assert data["active"] is True
        assert data["last_checked"] is None

    async def test_create_monitor_invalid_email(self, client: AsyncClient):
        """Test that invalid email is rejected."""
        response = await client.post(
            "/api/monitors",
            json={
                "user_email": "not-an-email",
                "company_name": "Acme",
                "product_name": "Widget",
                "url": "https://acme.com/releases",
                "interest_description": "Security updates",
            },
        )
        assert response.status_code == 422

    async def test_list_monitors_empty(self, client: AsyncClient):
        """Test listing monitors when none exist."""
        response = await client.get("/api/monitors")
        assert response.status_code == 200
        assert response.json() == []

    async def test_list_monitors(self, client: AsyncClient, sample_monitor: Monitor):
        """Test listing monitors."""
        response = await client.get("/api/monitors")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["id"] == sample_monitor.id
        assert data[0]["company_name"] == sample_monitor.company_name

    async def test_list_monitors_pagination(self, client: AsyncClient):
        """Test monitor pagination."""
        # Create 5 monitors
        for i in range(5):
            await client.post(
                "/api/monitors",
                json={
                    "user_email": f"test{i}@example.com",
                    "company_name": f"Company {i}",
                    "product_name": "Product",
                    "url": f"https://example{i}.com/releases",
                    "interest_description": "Test interest description",
                },
            )

        # Get first 2
        response = await client.get("/api/monitors?limit=2")
        assert response.status_code == 200
        assert len(response.json()) == 2

        # Get next 2
        response = await client.get("/api/monitors?skip=2&limit=2")
        assert response.status_code == 200
        assert len(response.json()) == 2

    async def test_get_monitor(self, client: AsyncClient, sample_monitor: Monitor):
        """Test getting a specific monitor."""
        response = await client.get(f"/api/monitors/{sample_monitor.id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == sample_monitor.id
        assert data["company_name"] == sample_monitor.company_name

    async def test_get_monitor_not_found(self, client: AsyncClient):
        """Test getting a non-existent monitor."""
        response = await client.get("/api/monitors/999")
        assert response.status_code == 404

    async def test_update_monitor(self, client: AsyncClient, sample_monitor: Monitor):
        """Test updating a monitor."""
        response = await client.put(
            f"/api/monitors/{sample_monitor.id}",
            json={"company_name": "New Acme Corp"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["company_name"] == "New Acme Corp"
        # Other fields unchanged
        assert data["product_name"] == sample_monitor.product_name

    async def test_update_monitor_deactivate(
        self, client: AsyncClient, sample_monitor: Monitor
    ):
        """Test deactivating a monitor."""
        response = await client.put(
            f"/api/monitors/{sample_monitor.id}",
            json={"active": False},
        )
        assert response.status_code == 200
        assert response.json()["active"] is False

    async def test_delete_monitor(self, client: AsyncClient, sample_monitor: Monitor):
        """Test deleting a monitor."""
        response = await client.delete(f"/api/monitors/{sample_monitor.id}")
        assert response.status_code == 204

        # Verify it's gone
        response = await client.get(f"/api/monitors/{sample_monitor.id}")
        assert response.status_code == 404

    async def test_delete_monitor_not_found(self, client: AsyncClient):
        """Test deleting a non-existent monitor."""
        response = await client.delete("/api/monitors/999")
        assert response.status_code == 404
