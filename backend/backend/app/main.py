"""FastAPI application entrypoint and factory."""

from __future__ import annotations

import logging
import time
import uuid

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_v1_router
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging_config import configure_logging

logger = logging.getLogger("app.http")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application without opening DB connections."""
    settings = get_settings()
    configure_logging(debug=settings.APP_DEBUG)

    app = FastAPI(
        title="Road Accident Severity Prediction & Hospital Recommendation API",
        version="0.1.0",
        description=(
            "Academic decision-support backend combining authentication, RBAC, "
            "curated static Hyderabad hospital recommendations (Haversine distance), "
            "approved 12-feature UK STATS19 prediction foundation (returns 503 until "
            "a trained model artifact is activated), on-demand streamed PDF/CSV reports, "
            "and admin governance APIs. "
            "NOTE: Does not track live hospital bed, ICU, or ambulance availability."
        ),
        openapi_url=f"{settings.API_V1_PREFIX}/openapi.json",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
    )

    @app.middleware("http")
    async def request_context_middleware(request: Request, call_next) -> Response:
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        start = time.perf_counter()
        response: Response = await call_next(request)
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        logger.info(
            "method=%s path=%s status=%d duration_ms=%.1f request_id=%s",
            request.method,
            request.url.path,
            response.status_code,
            elapsed_ms,
            request_id,
        )
        return response

    register_exception_handlers(app)
    app.include_router(api_v1_router, prefix=settings.API_V1_PREFIX)
    return app


app = create_app()
