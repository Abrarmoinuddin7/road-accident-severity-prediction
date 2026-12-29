"""Public read-only endpoints (OD-03 static Hyderabad hospital preview)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.constants import (
    HOSPITAL_DISCLAIMER,
    PILOT_BOUNDS_MAX_LAT,
    PILOT_BOUNDS_MAX_LNG,
    PILOT_BOUNDS_MIN_LAT,
    PILOT_BOUNDS_MIN_LNG,
    PUBLIC_HOSPITAL_PREVIEW_LIMIT,
)
from app.core.database import get_db
from app.schemas.hospital import (
    PublicHospitalPreviewItem,
    PublicHospitalPreviewResponse,
)
from app.services.hospital_service import list_hospitals

router = APIRouter(prefix="/public", tags=["System & Public"])


@router.get("/hospitals/preview", response_model=PublicHospitalPreviewResponse)
def public_hospitals_preview(
    session: Annotated[Session, Depends(get_db)],
    limit: int = Query(
        default=PUBLIC_HOSPITAL_PREVIEW_LIMIT,
        ge=1,
        le=PUBLIC_HOSPITAL_PREVIEW_LIMIT,
    ),
) -> PublicHospitalPreviewResponse:
    """Return a limited static preview of curated Hyderabad hospitals (OD-03)."""
    items, _ = list_hospitals(
        session, page=1, page_size=limit, include_inactive=False
    )
    return PublicHospitalPreviewResponse(
        items=[PublicHospitalPreviewItem.model_validate(h) for h in items],
        total_returned=len(items),
        pilot_bounds={
            "min_latitude": PILOT_BOUNDS_MIN_LAT,
            "max_latitude": PILOT_BOUNDS_MAX_LAT,
            "min_longitude": PILOT_BOUNDS_MIN_LNG,
            "max_longitude": PILOT_BOUNDS_MAX_LNG,
        },
        disclaimer=HOSPITAL_DISCLAIMER,
    )
