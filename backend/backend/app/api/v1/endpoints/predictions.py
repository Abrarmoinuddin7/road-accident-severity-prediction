"""Prediction schema, honest model-not-ready inference, history, and OD-05 hard-delete endpoints."""

from __future__ import annotations

import math
import uuid
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.orm import Session

from app.api.deps import PaginationQuery, assert_owner_or_admin, get_current_user
from app.core.database import get_db
from app.core.rate_limit import client_key, prediction_limiter
from app.models.user import User
from app.schemas.common import MessageResponse, PaginatedResponse
from app.schemas.prediction import (
    FormSchemaResponse,
    PredictionCreateRequest,
    PredictionResponse,
)
from app.services.prediction_service import (
    delete_prediction,
    get_form_schema,
    get_prediction_or_404,
    get_prediction_recommendations,
    list_predictions_for_user,
    run_prediction,
)

router = APIRouter(prefix="/predictions", tags=["Predictions"])


@router.get("/form-schema", response_model=FormSchemaResponse)
def prediction_form_schema(
    _current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db)],
) -> FormSchemaResponse:
    """Return the approved 12-feature UK STATS19 core schema and model readiness state."""
    return get_form_schema(session)


@router.post("", response_model=PredictionResponse, status_code=status.HTTP_201_CREATED)
def create_prediction(
    request: Request,
    payload: PredictionCreateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db)],
) -> PredictionResponse:
    """Validate 12 core features and invoke database-gated model inference."""
    prediction_limiter.check(client_key(request, "predictions"))
    prediction, recommendations = run_prediction(session, user=current_user, payload=payload)
    response = PredictionResponse.model_validate(prediction)
    response.recommended_hospitals = recommendations
    return response


@router.get("", response_model=PaginatedResponse[PredictionResponse])
def list_my_predictions(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db)],
    pagination: Annotated[PaginationQuery, Depends()],
    severity: str | None = Query(default=None, pattern="^(Slight|Serious|Fatal)$"),
    from_date: Annotated[datetime | None, Query()] = None,
    to_date: Annotated[datetime | None, Query()] = None,
) -> PaginatedResponse[PredictionResponse]:
    """List the authenticated user's own prediction history (paginated)."""
    items, total = list_predictions_for_user(
        session,
        user_id=current_user.id,
        page=pagination.page,
        page_size=pagination.page_size,
        severity=severity,
        from_date=from_date,
        to_date=to_date,
    )
    total_pages = math.ceil(total / pagination.page_size) if total else 0
    return PaginatedResponse(
        items=[PredictionResponse.model_validate(p) for p in items],
        total=total,
        page=pagination.page,
        page_size=pagination.page_size,
        total_pages=total_pages,
    )


@router.get("/{prediction_id}", response_model=PredictionResponse)
def get_prediction_detail(
    prediction_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db)],
) -> PredictionResponse:
    """Retrieve a saved prediction and its linked recommendations (owner or admin only)."""
    prediction = get_prediction_or_404(session, prediction_id)
    assert_owner_or_admin(prediction.user_id, current_user)
    response = PredictionResponse.model_validate(prediction)
    response.recommended_hospitals = get_prediction_recommendations(session, prediction.id)
    return response


@router.delete("/{prediction_id}", response_model=MessageResponse)
def remove_prediction(
    prediction_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db)],
) -> MessageResponse:
    """Hard-delete a prediction (OD-05: cascades recommendations, sets reports.prediction_id NULL)."""
    prediction = get_prediction_or_404(session, prediction_id)
    assert_owner_or_admin(prediction.user_id, current_user)
    delete_prediction(session, prediction)
    return MessageResponse(message="Prediction deleted successfully.")
