"""Shared test fixtures."""

import asyncio
from collections.abc import AsyncGenerator
from unittest.mock import AsyncMock, MagicMock

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.core.database import Base
from src.core.models import Change, Monitor
from src.llm.base import AnalysisResult, BaseLLMProvider


@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture
async def db_engine():
    """Create in-memory database engine for testing."""
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        echo=False,
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(db_engine) -> AsyncGenerator[AsyncSession, None]:
    """Create database session for testing."""
    async_session = async_sessionmaker(
        db_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    async with async_session() as session:
        yield session


@pytest_asyncio.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Create test client with database override."""
    from src.api.dependencies import get_db
    from src.api.main import app

    # Override the database dependency
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
        follow_redirects=True,
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def sample_monitor(db_session: AsyncSession) -> Monitor:
    """Create a sample monitor for testing."""
    monitor = Monitor(
        user_email="test@example.com",
        company_name="Acme Corp",
        product_name="Widget Pro",
        url="https://acme.com/releases",
        interest_description="Security updates and API changes",
    )
    db_session.add(monitor)
    await db_session.commit()
    await db_session.refresh(monitor)
    return monitor


@pytest_asyncio.fixture
async def sample_change(db_session: AsyncSession, sample_monitor: Monitor) -> Change:
    """Create a sample change for testing."""
    change = Change(
        monitor_id=sample_monitor.id,
        summary="New security patch released for API v2",
        relevance_score=0.85,
    )
    db_session.add(change)
    await db_session.commit()
    await db_session.refresh(change)
    return change


@pytest.fixture
def mock_llm_provider() -> MagicMock:
    """Create a mock LLM provider."""
    provider = MagicMock(spec=BaseLLMProvider)
    provider.analyze_changes = AsyncMock(
        return_value=AnalysisResult(
            has_relevant_changes=True,
            summary="Test change detected: new security patch",
            relevance_score=0.85,
            key_points=["Security patch", "API update"],
        )
    )
    return provider


@pytest.fixture
def mock_llm_provider_no_changes() -> MagicMock:
    """Create a mock LLM provider that reports no changes."""
    provider = MagicMock(spec=BaseLLMProvider)
    provider.analyze_changes = AsyncMock(
        return_value=AnalysisResult(
            has_relevant_changes=False,
            summary="No relevant changes detected",
            relevance_score=0.1,
            key_points=[],
        )
    )
    return provider
