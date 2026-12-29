"""Health, readiness, and public project overview endpoints."""

from __future__ import annotations

import logging
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.constants import (
    HOSPITAL_DISCLAIMER,
    MODEL_DOMAIN_DISCLAIMER,
    PILOT_BOUNDS_MAX_LAT,
    PILOT_BOUNDS_MAX_LNG,
    PILOT_BOUNDS_MIN_LAT,
    PILOT_BOUNDS_MIN_LNG,
    SEVERITY_CLASSES,
)
from app.core.database import get_db
from app.schemas.common import HealthResponse, PublicOverviewResponse, ReadinessResponse
from app.services.prediction_service import _is_model_artifact_ready

router = APIRouter(tags=["System & Public"])
logger = logging.getLogger("app.health")


@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    """Liveness probe — does not connect to the database."""
    return HealthResponse(status="ok", app_env=get_settings().APP_ENV)


@router.get("/health/ready", response_model=ReadinessResponse)
def readiness_check(session: Annotated[Session, Depends(get_db)]) -> ReadinessResponse:
    """Readiness probe using a safe read-only SELECT 1 query and active-model check."""
    db_ok = False
    model_ready = False
    try:
        session.execute(text("SELECT 1"))
        db_ok = True
        model_ready, _ = _is_model_artifact_ready(session)
    except (SQLAlchemyError, RuntimeError) as exc:
        logger.warning("readiness_db_check_failed type=%s", type(exc).__name__)
        db_ok = False
    overall = "ready" if db_ok else "degraded"
    return ReadinessResponse(
        status=overall,
        database_connected=db_ok,
        active_model_ready=model_ready,
    )


@router.get("/public/overview", response_model=PublicOverviewResponse)
def public_overview() -> PublicOverviewResponse:
    """Public project metadata, pilot bounds, severity classes, and disclaimers."""
    return PublicOverviewResponse(
        project_name="Road Accident Severity Prediction and Hospital Recommendation System",
        pilot_region="Greater Hyderabad pilot rectangle (Telangana, India)",
        pilot_bounds={
            "min_latitude": PILOT_BOUNDS_MIN_LAT,
            "max_latitude": PILOT_BOUNDS_MAX_LAT,
            "min_longitude": PILOT_BOUNDS_MIN_LNG,
            "max_longitude": PILOT_BOUNDS_MAX_LNG,
        },
        severity_classes=list(SEVERITY_CLASSES),
        model_disclaimer=MODEL_DOMAIN_DISCLAIMER,
        hospital_disclaimer=HOSPITAL_DISCLAIMER,
        meta={
            "distance_method": "haversine",
            "live_bed_tracking": False,
        },
    )
