"""Authenticated hospital listing, detail, and Haversine recommendation endpoints."""

from __future__ import annotations

import math
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import PaginationQuery, get_current_user
from app.core.constants import HOSPITAL_DISCLAIMER
from app.core.database import get_db
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.hospital import (
    HospitalRecommendRequest,
    HospitalRecommendResponse,
    HospitalResponse,
)
from app.services.hospital_service import (
    get_hospital_or_404,
    list_hospitals,
    recommend_hospitals,
)

router = APIRouter(prefix="/hospitals", tags=["Hospitals"])


@router.get("", response_model=PaginatedResponse[HospitalResponse])
def get_hospitals(
    _current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db)],
    pagination: Annotated[PaginationQuery, Depends()],
    q: str | None = Query(default=None, max_length=120),
    locality: str | None = Query(default=None, max_length=120),
    hospital_type: str | None = Query(default=None, max_length=60),
    require_emergency_flag: bool = Query(default=False),
    require_trauma_flag: bool = Query(default=False),
) -> PaginatedResponse[HospitalResponse]:
    """List curated active Hyderabad hospitals with pagination and verified-flag filtering."""
    items, total = list_hospitals(
        session,
        page=pagination.page,
        page_size=pagination.page_size,
        q=q,
        locality=locality,
        hospital_type=hospital_type,
        require_emergency_flag=require_emergency_flag,
        require_trauma_flag=require_trauma_flag,
        include_inactive=False,
    )
    total_pages = math.ceil(total / pagination.page_size) if total else 0
    return PaginatedResponse(
        items=[HospitalResponse.model_validate(h) for h in items],
        total=total,
        page=pagination.page,
        page_size=pagination.page_size,
        total_pages=total_pages,
    )


@router.get("/{hospital_id}", response_model=HospitalResponse)
def get_hospital_detail(
    hospital_id: uuid.UUID,
    _current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db)],
) -> HospitalResponse:
    """Retrieve static metadata and provenance for one active hospital."""
    hospital = get_hospital_or_404(session, hospital_id, active_only=True)
    return HospitalResponse.model_validate(hospital)


@router.post("/recommend", response_model=HospitalRecommendResponse)
def post_recommend_hospitals(
    payload: HospitalRecommendRequest,
    _current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db)],
) -> HospitalRecommendResponse:
    """Rank active curated Hyderabad hospitals distance-first via Haversine (OD-04, OD-06)."""
    within_bounds, warning, recs = recommend_hospitals(
        session,
        latitude=payload.latitude,
        longitude=payload.longitude,
        max_radius_km=payload.max_radius_km,
        hospital_type=payload.hospital_type,
        require_emergency_flag=payload.require_emergency_flag,
        require_trauma_flag=payload.require_trauma_flag,
        limit=payload.limit,
    )
    return HospitalRecommendResponse(
        latitude=payload.latitude,
        longitude=payload.longitude,
        within_pilot_bounds=within_bounds,
        bounds_warning=warning,
        recommendations=recs,
        disclaimer=HOSPITAL_DISCLAIMER,
    )
