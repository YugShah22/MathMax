"""
FastAPI application factory and global error handling.
"""
from __future__ import annotations

import hmac
import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pymongo.errors import PyMongoError

from app.api.routes import (
    auth,
    health,
    examinations,
    questions,
    answer_keys,
    rubrics,
    documents,
    subjects,
    papers,
    submissions,
    enrollments,
    reevaluations,
    results,
    analytics,
    export,
    uploads,
)
from app.core.config import get_settings
from app.core.logging import setup_logging
from app.db.client import close_mongo_connection, connect_to_mongo, get_database
from app.db.indexes import ensure_indexes

setup_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Manage MongoDB connection for the application lifetime."""
    logger.info("Starting MathMax API …")
    connect_to_mongo()
    ensure_indexes(get_database())
    yield
    close_mongo_connection()
    logger.info("MathMax API shut down.")


def create_app() -> FastAPI:
    settings = get_settings()

    is_prod = settings.ENVIRONMENT == "production"
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description=(
            "MathMax API — AI-powered mathematics examination management platform.\n\n"
            "Authenticate via `POST /api/v1/auth/login` (HttpOnly cookie or Bearer token)."
        ),
        docs_url=None if is_prod else "/docs",
        redoc_url=None if is_prod else "/redoc",
        openapi_url=None if is_prod else "/openapi.json",
        lifespan=lifespan,
    )

    # ── CORS ──────────────────────────────────────────────────────────────────
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", settings.CSRF_HEADER_NAME, "X-Auth-Mode"],
    )

    # ── CSRF Protection for cookie-authenticated mutations ────────────────────
    csrf_exempt_paths = {
        f"{settings.API_V1_PREFIX}/auth/login",
        f"{settings.API_V1_PREFIX}/auth/register",
    }

    @app.middleware("http")
    async def csrf_protect_middleware(request: Request, call_next):
        if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
            path = request.url.path
            auth_hdr = request.headers.get("authorization", "")
            has_nonempty_bearer = auth_hdr.lower().startswith("bearer ") and bool(auth_hdr[7:].strip())
            has_auth_cookie = settings.AUTH_COOKIE_NAME in request.cookies
            if path.startswith(settings.API_V1_PREFIX) and path not in csrf_exempt_paths:
                if has_auth_cookie and not has_nonempty_bearer:
                    csrf_cookie = request.cookies.get(settings.CSRF_COOKIE_NAME, "")
                    csrf_header = request.headers.get(settings.CSRF_HEADER_NAME, "")
                    if not csrf_cookie or not csrf_header or not hmac.compare_digest(csrf_cookie, csrf_header):
                        return JSONResponse(
                            status_code=status.HTTP_403_FORBIDDEN,
                            content={"detail": "CSRF validation failed."},
                        )
        return await call_next(request)

    # ── Global exception handlers ─────────────────────────────────────────────

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        errors = [
            {"field": ".".join(str(loc) for loc in e["loc"]), "message": e["msg"]}
            for e in exc.errors()
        ]
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={"detail": "Validation error.", "errors": errors},
        )

    @app.exception_handler(PyMongoError)
    async def mongo_error_handler(
        _request: Request, exc: PyMongoError
    ) -> JSONResponse:
        logger.error("MongoDB error: %s", exc, exc_info=True)
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"detail": "Database error. Please try again later."},
        )

    @app.exception_handler(Exception)
    async def unhandled_error_handler(
        _request: Request, exc: Exception
    ) -> JSONResponse:
        logger.error("Unhandled exception: %s", exc, exc_info=True)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "An unexpected error occurred."},
        )

    # ── Routers ───────────────────────────────────────────────────────────────
    prefix = settings.API_V1_PREFIX
    app.include_router(health.router, prefix=prefix)
    app.include_router(auth.router, prefix=prefix)
    app.include_router(examinations.router, prefix=prefix)
    app.include_router(questions.router, prefix=prefix)
    app.include_router(answer_keys.router, prefix=prefix)
    app.include_router(rubrics.router, prefix=prefix)
    app.include_router(documents.router, prefix=prefix)
    app.include_router(subjects.router, prefix=prefix)
    app.include_router(papers.router, prefix=prefix)
    app.include_router(submissions.router, prefix=prefix)
    app.include_router(enrollments.router, prefix=prefix)
    app.include_router(reevaluations.router, prefix=prefix)
    app.include_router(results.router, prefix=prefix)
    app.include_router(analytics.router, prefix=prefix)
    app.include_router(export.router, prefix=prefix)
    app.include_router(uploads.router, prefix=prefix)

    return app


app = create_app()

