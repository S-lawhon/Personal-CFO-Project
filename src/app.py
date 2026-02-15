"""FastAPI application for the Personal CFO system."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config.settings import settings
from src.api.routes import (
    advisors,
    analytics,
    budgets,
    entities,
    integrations,
    mna,
    reports,
    users,
)

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Personal CFO System for the LASI Division of Larson Financial Holdings. "
        "Provides financial monitoring, compensation management, analytics, "
        "scenario analysis, M&A tools, and reporting across all LASI entities."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(users.router, prefix="/api/v1")
app.include_router(entities.router, prefix="/api/v1")
app.include_router(advisors.router, prefix="/api/v1")
app.include_router(analytics.router, prefix="/api/v1")
app.include_router(budgets.router, prefix="/api/v1")
app.include_router(mna.router, prefix="/api/v1")
app.include_router(reports.router, prefix="/api/v1")
app.include_router(integrations.router, prefix="/api/v1")


@app.get("/")
async def root():
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "status": "running",
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy"}
