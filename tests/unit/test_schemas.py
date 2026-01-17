"""Unit tests for Pydantic schemas."""

import pytest
from pydantic import ValidationError

from src.core.schemas import MonitorCreate, MonitorUpdate


class TestMonitorCreate:
    """Tests for MonitorCreate schema."""

    def test_valid_monitor(self):
        """Test creating a valid monitor."""
        monitor = MonitorCreate(
            user_email="test@example.com",
            company_name="Acme",
            product_name="Widget",
            url="https://acme.com/releases",
            interest_description="Security updates and patches",
        )
        assert monitor.user_email == "test@example.com"
        assert monitor.company_name == "Acme"
        assert str(monitor.url) == "https://acme.com/releases"

    def test_invalid_email(self):
        """Test that invalid email is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            MonitorCreate(
                user_email="not-an-email",
                company_name="Acme",
                product_name="Widget",
                url="https://acme.com/releases",
                interest_description="Security updates",
            )
        assert "user_email" in str(exc_info.value)

    def test_invalid_url(self):
        """Test that invalid URL is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            MonitorCreate(
                user_email="test@example.com",
                company_name="Acme",
                product_name="Widget",
                url="not-a-url",
                interest_description="Security updates",
            )
        assert "url" in str(exc_info.value)

    def test_empty_company_name(self):
        """Test that empty company name is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            MonitorCreate(
                user_email="test@example.com",
                company_name="",
                product_name="Widget",
                url="https://acme.com/releases",
                interest_description="Security updates",
            )
        assert "company_name" in str(exc_info.value)

    def test_short_interest_description(self):
        """Test that short interest description is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            MonitorCreate(
                user_email="test@example.com",
                company_name="Acme",
                product_name="Widget",
                url="https://acme.com/releases",
                interest_description="Short",  # Less than 10 chars
            )
        assert "interest_description" in str(exc_info.value)


class TestMonitorUpdate:
    """Tests for MonitorUpdate schema."""

    def test_partial_update(self):
        """Test partial update with only some fields."""
        update = MonitorUpdate(company_name="New Acme")
        assert update.company_name == "New Acme"
        assert update.user_email is None
        assert update.active is None

    def test_update_active_status(self):
        """Test updating active status."""
        update = MonitorUpdate(active=False)
        assert update.active is False

    def test_empty_update(self):
        """Test empty update (all None)."""
        update = MonitorUpdate()
        data = update.model_dump(exclude_unset=True)
        assert data == {}
