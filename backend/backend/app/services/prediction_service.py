"""Prediction history, schema, and database-gated ML/DL inference service.

IMPORTANT:
- Model activation is strictly controlled by `model_runs.is_active_model = true`
  with `status = 'completed'`. This module never bypasses that database gate.
- Loads ONLY verified local artifacts residing strictly inside `storage/models/`
  with an explicit `model_metadata.json` manifest recording `validated_for_india=false`.
- Hyderabad coordinates are never passed to the UK STATS19 severity model; they are
  used strictly for separate straight-line (Haversine) hospital ranking.
- Returns HTTP 503 MODEL_NOT_READY whenever no valid active model is available.
"""

from __future__ import annotations

import json
import logging
import threading
import uuid
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.constants import (
    CORE_FEATURE_SCHEMA,
    HOSPITAL_DISCLAIMER,
    MODEL_DOMAIN_DISCLAIMER,
    PILOT_BOUNDS_MAX_LAT,
    PILOT_BOUNDS_MAX_LNG,
    PILOT_BOUNDS_MIN_LAT,
    PILOT_BOUNDS_MIN_LNG,
    SEVERITY_CLASSES,
)
from app.core.exceptions import NotFoundError, ServiceUnavailableError
from app.models.hospital import Hospital
from app.models.model_run import ModelRun
from app.models.prediction import Prediction
from app.models.prediction_hospital_recommendation import (
    PredictionHospitalRecommendation,
)
from app.models.user import User
from app.schemas.hospital import HospitalRecommendationItem
from app.schemas.prediction import FormSchemaResponse, PredictionCreateRequest
from app.services.hospital_service import recommend_hospitals
from app.services.ml_inference import (
    DEFAULT_MODELS_ROOT,
    LoadedArtifactBundle,
    load_verified_bundle,
)
from app.services.model_run_service import get_active_model_run

logger = logging.getLogger("app.predictions")

PROJECT_ROOT: Path = DEFAULT_MODELS_ROOT.parents[1]

_bundle_cache_lock = threading.Lock()
_bundle_cache: dict[tuple[str, int], LoadedArtifactBundle] = {}


def clear_model_bundle_cache() -> None:
    """Clear the process-local cached model bundle (intended for tests or reloads)."""
    with _bundle_cache_lock:
        _bundle_cache.clear()


def _resolve_artifact_path(raw_path: str) -> Path:
    """Resolve a stored relative or absolute path relative to PROJECT_ROOT."""
    p = Path(raw_path)
    return p.resolve() if p.is_absolute() else (PROJECT_ROOT / p).resolve()


def _validate_active_artifact_dir(active: ModelRun) -> Path:
    """Verify active ModelRun paths lie inside DEFAULT_MODELS_ROOT and share a manifest dir."""
    if not active.artifact_path or not active.preprocessor_path:
        raise ValueError("Active model run is missing artifact_path or preprocessor_path.")

    models_root = DEFAULT_MODELS_ROOT.resolve()
    model_file = _resolve_artifact_path(active.artifact_path)
    prep_file = _resolve_artifact_path(active.preprocessor_path)

    for label, fp in (("artifact_path", model_file), ("preprocessor_path", prep_file)):
        if models_root not in fp.parents:
            raise ValueError(f"{label} escapes approved local models directory.")
        if not fp.is_file():
            raise FileNotFoundError(f"Missing {label} file.")

    version_dir = model_file.parent
    if prep_file.parent != version_dir:
        raise ValueError("Model artifact and preprocessor must reside in the same version directory.")

    meta_path = version_dir / "model_metadata.json"
    if not meta_path.is_file():
        raise FileNotFoundError("Missing model_metadata.json in active model directory.")

    metadata = json.loads(meta_path.read_text(encoding="utf-8"))
    if metadata.get("validated_for_india") is not False:
        raise ValueError("model_metadata.json must explicitly set validated_for_india=false.")

    # Guard against DB metadata pointing silently to an incompatible model file/version
    if str(metadata.get("selected_model_file")) != model_file.name:
        raise ValueError("Active model artifact_path does not match model_metadata.json.")
    if str(metadata.get("preprocessor_file")) != prep_file.name:
        raise ValueError("Active model preprocessor_path does not match model_metadata.json.")
    if str(metadata.get("selected_model_family")) != active.model_family:
        raise ValueError("Active model_family does not match model_metadata.json.")
    if str(metadata.get("version")) != active.version_label:
        raise ValueError("Active version_label does not match model_metadata.json.")
    if str(metadata.get("selected_model_name")) != active.model_name:
        raise ValueError("Active model_name does not match model_metadata.json.")

    return version_dir


def _get_cached_bundle(version_dir: Path, model_file: Path) -> LoadedArtifactBundle:
    """Load and cache a verified artifact bundle keyed by resolved path and mtime."""
    cache_key = (str(version_dir.resolve()), model_file.stat().st_mtime_ns)
    with _bundle_cache_lock:
        cached = _bundle_cache.get(cache_key)
        if cached is not None:
            return cached
        bundle = load_verified_bundle(version_dir, allowed_root=DEFAULT_MODELS_ROOT)
        _bundle_cache.clear()
        _bundle_cache[cache_key] = bundle
        return bundle


def _is_model_artifact_ready(session: Session) -> tuple[bool, uuid.UUID | None]:
    """Return (ready, active_model_run_id) without bypassing DB activation state."""
    active = get_active_model_run(session)
    if active is None:
        return False, None
    try:
        _validate_active_artifact_dir(active)
        return True, active.id
    except (OSError, ValueError, json.JSONDecodeError, KeyError) as exc:
        logger.warning("active_model_artifact_invalid reason=%s", type(exc).__name__)
        return False, active.id


def get_form_schema(session: Session) -> FormSchemaResponse:
    """Serve the approved 12-feature UK STATS19 core schema and model readiness state."""
    ready, active_id = _is_model_artifact_ready(session)
    return FormSchemaResponse(
        active_model_ready=ready,
        active_model_run_id=active_id,
        severity_classes=list(SEVERITY_CLASSES),
        features=CORE_FEATURE_SCHEMA,
        pilot_bounds={
            "min_latitude": PILOT_BOUNDS_MIN_LAT,
            "max_latitude": PILOT_BOUNDS_MAX_LAT,
            "min_longitude": PILOT_BOUNDS_MIN_LNG,
            "max_longitude": PILOT_BOUNDS_MAX_LNG,
        },
        model_disclaimer=MODEL_DOMAIN_DISCLAIMER,
        hospital_disclaimer=HOSPITAL_DISCLAIMER,
    )


def _build_explanation_summary(
    predicted_severity: str,
    class_probabilities: dict[str, float],
    model_name: str,
    model_version: str,
) -> str:
    probs_text = ", ".join(
        f"{cls}: {prob * 100:.1f}%" for cls, prob in class_probabilities.items()
    )
    return (
        f"Predicted '{predicted_severity}' using {model_name} ({model_version}) "
        f"[{probs_text}]. {MODEL_DOMAIN_DISCLAIMER}"
    )


def run_prediction(
    session: Session, *, user: User, payload: PredictionCreateRequest
) -> tuple[Prediction, list[HospitalRecommendationItem]]:
    """Run database-gated severity inference and persist prediction + hospital rankings.

    Raises ServiceUnavailableError (503 MODEL_NOT_READY) if no active model exists in
    Supabase or if its local artifacts/metadata fail integrity verification.
    """
    active = get_active_model_run(session)
    if active is None:
        raise ServiceUnavailableError(
            "No trained and activated severity model is ready yet. "
            "Standalone hospital recommendations remain available via "
            "POST /api/v1/hospitals/recommend.",
            code="MODEL_NOT_READY",
        )

    try:
        version_dir = _validate_active_artifact_dir(active)
        model_file = _resolve_artifact_path(active.artifact_path or "")
        bundle = _get_cached_bundle(version_dir, model_file)
        inference = bundle.predict(payload.features)
    except (OSError, ValueError, json.JSONDecodeError, KeyError, RuntimeError) as exc:
        logger.warning("model_inference_unavailable type=%s", type(exc).__name__)
        raise ServiceUnavailableError(
            "The active severity model artifacts could not be verified or loaded safely.",
            code="MODEL_NOT_READY",
        ) from exc

    # Hospital recommendation is strictly separate from UK STATS19 model inputs.
    within_bounds, _warning, recommendations = recommend_hospitals(
        session,
        latitude=payload.location.latitude,
        longitude=payload.location.longitude,
        max_radius_km=payload.hospital_filters.max_radius_km,
        hospital_type=payload.hospital_filters.hospital_type,
        require_emergency_flag=payload.hospital_filters.require_emergency_flag,
        require_trauma_flag=payload.hospital_filters.require_trauma_flag,
        limit=payload.hospital_filters.limit,
    )

    predicted_severity = str(inference["predicted_severity"])
    class_probs: dict[str, float] = dict(inference["class_probabilities"])
    explanation_summary = _build_explanation_summary(
        predicted_severity,
        class_probs,
        str(inference["model_name"]),
        str(inference["model_version"]),
    )
    explanation_payload = {
        "method": "class_probability_summary",
        "model_version": inference["model_version"],
        "model_name": inference["model_name"],
        "model_family": inference["model_family"],
        "validated_for_india": False,
        "disclaimer": inference["disclaimer"],
        "class_probabilities": class_probs,
    }

    filter_snapshot = json.dumps(
        {
            "max_radius_km": payload.hospital_filters.max_radius_km,
            "hospital_type": payload.hospital_filters.hospital_type,
            "require_emergency_flag": payload.hospital_filters.require_emergency_flag,
            "require_trauma_flag": payload.hospital_filters.require_trauma_flag,
            "limit": payload.hospital_filters.limit,
        },
        sort_keys=True,
    )[:255]

    prediction = Prediction(
        id=uuid.uuid4(),
        user_id=user.id,
        model_run_id=active.id,
        input_features=payload.features.model_dump(),
        latitude=payload.location.latitude,
        longitude=payload.location.longitude,
        location_label=payload.location.location_label,
        predicted_severity=predicted_severity,
        class_probabilities=class_probs,
        explanation_payload=explanation_payload,
        explanation_summary=explanation_summary,
        within_pilot_bounds=within_bounds,
        created_at=datetime.now(UTC),
    )
    session.add(prediction)
    session.flush()

    for rec in recommendations:
        session.add(
            PredictionHospitalRecommendation(
                id=uuid.uuid4(),
                prediction_id=prediction.id,
                hospital_id=rec.hospital_id,
                rank_order=rec.rank_order,
                distance_km=rec.distance_km,
                distance_method=rec.distance_method,
                ranking_score=None,  # OD-04 strict distance-first ranking
                filter_snapshot=filter_snapshot,
                created_at=datetime.now(UTC),
            )
        )

    session.commit()
    session.refresh(prediction)
    return prediction, recommendations


def list_predictions_for_user(
    session: Session,
    *,
    user_id: uuid.UUID,
    page: int,
    page_size: int,
    severity: str | None = None,
    from_date: datetime | None = None,
    to_date: datetime | None = None,
) -> tuple[list[Prediction], int]:
    stmt = select(Prediction).where(Prediction.user_id == user_id)
    count_stmt = select(func.count(Prediction.id)).where(Prediction.user_id == user_id)
    if severity:
        stmt = stmt.where(Prediction.predicted_severity == severity)
        count_stmt = count_stmt.where(Prediction.predicted_severity == severity)
    if from_date:
        stmt = stmt.where(Prediction.created_at >= from_date)
        count_stmt = count_stmt.where(Prediction.created_at >= from_date)
    if to_date:
        stmt = stmt.where(Prediction.created_at <= to_date)
        count_stmt = count_stmt.where(Prediction.created_at <= to_date)

    total = int(session.execute(count_stmt).scalar_one())
    items = (
        session.execute(
            stmt.order_by(Prediction.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        .scalars()
        .all()
    )
    return list(items), total


def get_prediction_or_404(session: Session, prediction_id: uuid.UUID) -> Prediction:
    prediction = session.get(Prediction, prediction_id)
    if prediction is None:
        raise NotFoundError("Prediction not found.")
    return prediction


def get_prediction_recommendations(
    session: Session, prediction_id: uuid.UUID
) -> list[HospitalRecommendationItem]:
    rows = session.execute(
        select(PredictionHospitalRecommendation, Hospital)
        .join(Hospital, Hospital.id == PredictionHospitalRecommendation.hospital_id)
        .where(PredictionHospitalRecommendation.prediction_id == prediction_id)
        .order_by(PredictionHospitalRecommendation.rank_order.asc())
    ).all()
    return [
        HospitalRecommendationItem(
            rank_order=rec.rank_order,
            hospital_id=hosp.id,
            hospital_slug=hosp.hospital_slug,
            name=hosp.name,
            distance_km=round(float(rec.distance_km), 2),
            distance_method=rec.distance_method,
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
        for rec, hosp in rows
    ]


def delete_prediction(session: Session, prediction: Prediction) -> None:
    """Hard-delete a prediction (OD-05: cascades recommendations, sets reports.prediction_id NULL)."""
    session.delete(prediction)
    session.commit()
