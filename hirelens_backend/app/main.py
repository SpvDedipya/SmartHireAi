"""
HireLens AI – Application entry point.
Initialises the FastAPI instance, wires up middleware,
exception handlers, lifespan events, and routers.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.errors import HireLensException, http_error_handler, validation_error_handler
from app.core.logging import configure_logging
from app.database.db import init_db

import logging

logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────────────────────────
# Lifespan (startup / shutdown)
# ──────────────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Handles startup tasks (database init, index warm-up) and
    graceful shutdown cleanup.
    """
    configure_logging()
    logger.info("🚀  HireLens AI starting up …")
    init_db()
    logger.info("✅  Database tables initialised.")
    yield
    logger.info("🛑  HireLens AI shutting down …")


# ──────────────────────────────────────────────────────────────────
# Application factory
# ──────────────────────────────────────────────────────────────────
def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version="1.0.0",
        description=(
            "HireLens AI – AI-powered Recruitment Intelligence System. "
            "Semantically understands job descriptions and candidate profiles "
            "to produce explainable, ranked shortlists."
        ),
        openapi_url=f"{settings.API_V1_STR}/openapi.json",
        docs_url=f"{settings.API_V1_STR}/docs",
        redoc_url=f"{settings.API_V1_STR}/redoc",
        lifespan=lifespan,
    )

    # ── CORS ────────────────────────────────────────────────────────
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── Exception handlers ──────────────────────────────────────────
    app.add_exception_handler(HireLensException, http_error_handler)
    from fastapi.exceptions import RequestValidationError
    app.add_exception_handler(RequestValidationError, validation_error_handler)

    # ── Routers ──────────────────────────────────────────────────────
    app.include_router(api_router, prefix=settings.API_V1_STR)

    # ── Health check ────────────────────────────────────────────────
    @app.get("/health", tags=["System"], summary="Health check")
    async def health() -> JSONResponse:
        return JSONResponse({"status": "healthy", "service": settings.APP_NAME})

    return app


app = create_app()
