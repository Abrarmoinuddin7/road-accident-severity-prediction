"""Curated static Hyderabad hospital queries and Haversine recommendations (OD-04, OD-06, OD-08)."""

from __future__ import annotations

import math
import uuid
from datetime import UTC, datetime

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.constants import (
    OUT_OF_BOUNDS_WARNING,
    PILOT_BOUNDS_MAX_LAT,
    PILOT_BOUNDS_MAX_LNG,
    PILOT_BOUNDS_MIN_LAT,
    PILOT_BOUNDS_MIN_LNG,
)
from app.core.exceptions import ConflictError, NotFoundError
from app.models.hospital import Hospital
from app.models.user import User
from app.schemas.hospital import (
    AdminHospitalCreateRequest,
    AdminHospitalUpdateRequest,
    HospitalRecommendationItem,
)
from app.services.audit_service import record_audit_log

EARTH_RADIUS_KM = 6371.0


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Compute approximate straight-line (great-circle) distance in kilometers."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lng2 - lng1)
    a = (
        math.sin(dphi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    )
    return 2.0 * EARTH_RADIUS_KM * math.asin(min(1.0, math.sqrt(a)))


def is_within_pilot_bounds(latitude: float, longitude: float) -> bool:
    """Return True if coordinates fall inside the locked OD-08 Greater Hyderabad pilot rectangle."""
    return (
        PILOT_BOUNDS_MIN_LAT <= latitude <= PILOT_BOUNDS_MAX_LAT
        and PILOT_BOUNDS_MIN_LNG <= longitude <= PILOT_BOUNDS_MAX_LNG
    )


def list_hospitals(
    session: Session,
    *,
    page: int,
    page_size: int,
    q: str | None = None,
    locality: str | None = None,
    hospital_type: str | None = None,
    require_emergency_flag: bool = False,
    require_trauma_flag: bool = False,
    include_inactive: bool = False,
) -> tuple[list[Hospital], int]:
    """List curated hospitals with safe parameterized filtering and pagination."""
    stmt = select(Hospital)
    count_stmt = select(func.count(Hospital.id))

    def _apply(cond: object) -> None:
        nonlocal stmt, count_stmt
        stmt = stmt.where(cond)  # type: ignore[arg-type]
        count_stmt = count_stmt.where(cond)  # type: ignore[arg-type]

    if not include_inactive:
        _apply(Hospital.is_active.is_(True))
    if q:
        pattern = f"%{q.strip()}%"
        _apply(or_(Hospital.name.ilike(pattern), Hospital.locality.ilike(pattern)))
    if locality:
        _apply(Hospital.locality.ilike(f"%{locality.strip()}%"))
    if hospital_type:
        _apply(func.lower(Hospital.hospital_type) == hospital_type.strip().lower())
    # Only verified TRUE flags satisfy optional filters — never treat NULL as TRUE or FALSE.
    if require_emergency_flag:
        _apply(Hospital.has_emergency_flag.is_(True))
    if require_trauma_flag:
        _apply(Hospital.has_trauma_flag.is_(True))

    total = int(session.execute(count_stmt).scalar_one())
    items = (
        session.execute(
            stmt.order_by(Hospital.name.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        .scalars()
        .all()
    )
    return list(items), total


def get_hospital_or_404(
    session: Session, hospital_id: uuid.UUID, *, active_only: bool = False
) -> Hospital:
    hospital = session.get(Hospital, hospital_id)
    if hospital is None or (active_only and not hospital.is_active):
        raise NotFoundError("Hospital not found.")
    return hospital


def recommend_hospitals(
    session: Session,
    *,
    latitude: float,
    longitude: float,
    max_radius_km: float = 10.0,
    hospital_type: str | None = None,
    require_emergency_flag: bool = False,
    require_trauma_flag: bool = False,
    limit: int = 5,
) -> tuple[bool, str | None, list[HospitalRecommendationItem]]:
    """Rank active curated hospitals strictly distance-first using Haversine distance (OD-04, OD-06)."""
    within_bounds = is_within_pilot_bounds(latitude, longitude)
    warning = None if within_bounds else OUT_OF_BOUNDS_WARNING

    stmt = select(Hospital).where(Hospital.is_active.is_(True))
    if hospital_type:
        stmt = stmt.where(
            func.lower(Hospital.hospital_type) == hospital_type.strip().lower()
        )
    if require_emergency_flag:
        stmt = stmt.where(Hospital.has_emergency_flag.is_(True))
    if require_trauma_flag:
        stmt = stmt.where(Hospital.has_trauma_flag.is_(True))

    candidates = session.execute(stmt).scalars().all()
    scored: list[tuple[float, Hospital]] = []
    for hosp in candidates:
        dist = haversine_km(latitude, longitude, hosp.latitude, hosp.longitude)
        if dist <= max_radius_km:
            scored.append((dist, hosp))

    scored.sort(key=lambda pair: (pair[0], pair[1].name))
    top = scored[:limit]
    recommendations = [
        HospitalRecommendationItem(
            rank_order=idx,
            hospital_id=hosp.id,
            hospital_slug=hosp.hospital_slug,
            name=hosp.name,
            distance_km=round(dist, 2),
            distance_method="haversine",
            hospital_type=hosp.hospital_type,
            locality=hosp.locality,
            address=hosp.address,
            phone=hosp.phone,
            has_emergency_flag=hosp.has_emergency_flag,
            has_trauma_flag=hosp.has_trauma_flag,
            latitude=hosp.latitude,
            longitude=hosp.longitude,
            last_verified_date=hosp.last_verified_date,
        )
        for idx, (dist, hosp) in enumerate(top, start=1)
    ]
    return within_bounds, warning, recommendations


def create_hospital(
    session: Session, *, actor: User, payload: AdminHospitalCreateRequest
) -> Hospital:
    hospital = Hospital(
        id=uuid.uuid4(),
        **payload.model_dump(),
        is_active=True,
        updated_by=actor.id,
    )
    session.add(hospital)
    try:
        session.flush()
    except IntegrityError as exc:
        session.rollback()
        raise ConflictError("A hospital with this hospital_slug already exists.") from exc
    record_audit_log(
        session,
        actor_user_id=actor.id,
        action_type="HOSPITAL_CREATED",
        target_entity="hospitals",
        target_id=hospital.id,
        details={"hospital_slug": hospital.hospital_slug},
    )
    session.commit()
    session.refresh(hospital)
    return hospital


def update_hospital(
    session: Session,
    *,
    actor: User,
    hospital_id: uuid.UUID,
    payload: AdminHospitalUpdateRequest,
) -> Hospital:
    hospital = get_hospital_or_404(session, hospital_id)
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(hospital, field, value)
    if updates:
        hospital.updated_by = actor.id
        hospital.updated_at = datetime.now(UTC)
        record_audit_log(
            session,
            actor_user_id=actor.id,
            action_type="HOSPITAL_UPDATED",
            target_entity="hospitals",
            target_id=hospital.id,
            details={"fields": sorted(updates.keys())},
        )
        session.commit()
        session.refresh(hospital)
    return hospital


def archive_hospital(session: Session, *, actor: User, hospital_id: uuid.UUID) -> Hospital:
    """Soft-archive hospital (`is_active=False`) to preserve RESTRICT recommendation links."""
    hospital = get_hospital_or_404(session, hospital_id)
    hospital.is_active = False
    hospital.updated_by = actor.id
    hospital.updated_at = datetime.now(UTC)
    record_audit_log(
        session,
        actor_user_id=actor.id,
        action_type="HOSPITAL_ARCHIVED",
        target_entity="hospitals",
        target_id=hospital.id,
        details={"hospital_slug": hospital.hospital_slug},
    )
    session.commit()
    session.refresh(hospital)
    return hospital
