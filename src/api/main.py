"""FastAPI application entry point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from src.api.routes import changes, monitors, system
from src.core.database import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager for startup/shutdown."""
    # Startup: Initialize database
    await init_db()

    # Import and start scheduler (deferred to avoid circular imports)
    from src.monitoring.scheduler import get_scheduler

    scheduler = get_scheduler()
    scheduler.start()

    yield

    # Shutdown: Stop scheduler
    scheduler.shutdown(wait=True)


app = FastAPI(
    title="UpdateScout API",
    description="Monitor release notes pages and get notified of relevant changes",
    version="1.0.0",
    lifespan=lifespan,
)

# Include routers
app.include_router(system.router)
app.include_router(monitors.router)
app.include_router(changes.router)
