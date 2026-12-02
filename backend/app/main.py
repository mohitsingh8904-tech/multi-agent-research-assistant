"""
Multi-Agent Research Assistant — FastAPI Application Entry Point
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from app.api.auth import router as auth_router
from app.api.health import router as health_router
from app.api.reports import router as reports_router
from app.api.research import router as research_router
from app.config import settings
from app.database.database import close_db, init_db
from app.logging_config import setup_logging

# ── Lifespan ─────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown events."""
    setup_logging()
    settings.ensure_dirs()
    logger = logging.getLogger("app")
    logger.info("Starting Multi-Agent Research Assistant [demo_mode=%s]", settings.demo_mode)
    await init_db()
    yield
    await close_db()
    logger.info("Application shutdown complete.")


# ── App factory ───────────────────────────────────────────────────────────────

app = FastAPI(
    title="Multi-Agent Research Assistant",
    description=(
        "An AI-powered research assistant that uses specialized agents to "
        "search, analyze, fact-check, and synthesize research findings. "
        "Built as a B.Tech Final Year Project.\n\n"
        f"**Demo Mode**: {'✅ Active' if settings.demo_mode else '❌ Inactive'}"
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    contact={
        "name": "Multi-Agent Research Assistant",
        "email": "research@example.com",
    },
    license_info={"name": "MIT"},
)

# ── Middleware ────────────────────────────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)

# ── Routers ───────────────────────────────────────────────────────────────────

app.include_router(health_router)
app.include_router(auth_router)
app.include_router(research_router)
app.include_router(reports_router)


@app.get("/", tags=["Root"])
async def root():
    return {
        "message": "Multi-Agent Research Assistant API",
        "docs": "/docs",
        "redoc": "/redoc",
        "health": "/api/health",
        "demo_mode": settings.demo_mode,
        "version": "1.0.0",
    }
