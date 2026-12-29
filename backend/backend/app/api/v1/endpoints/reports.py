"""On-demand streamed PDF (ReportLab) and CSV report endpoints (OD-07, OD-09)."""

from __future__ import annotations

import math
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import (
    PaginationQuery,
    assert_owner_or_admin,
    get_current_user,
    require_admin,
)
from app.core.constants import MAX_PAGE_SIZE
from app.core.database import get_db
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.report import ReportResponse
from app.services.model_run_service import list_model_runs
from app.services.prediction_service import (
    get_prediction_or_404,
    get_prediction_recommendations,
    list_predictions_for_user,
)
from app.services.report_service import (
    build_model_comparison_csv,
    build_model_comparison_pdf,
    build_prediction_pdf,
    build_predictions_csv,
    get_report_or_404,
    list_reports,
    log_report,
)

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("", response_model=PaginatedResponse[ReportResponse])
def get_reports(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db)],
    pagination: Annotated[PaginationQuery, Depends()],
) -> PaginatedResponse[ReportResponse]:
    """List report history (own reports for users; all reports for admins)."""
    user_filter = None if current_user.role == "admin" else current_user.id
    items, total = list_reports(
        session,
        page=pagination.page,
        page_size=pagination.page_size,
        user_id=user_filter,
    )
    total_pages = math.ceil(total / pagination.page_size) if total else 0
    return PaginatedResponse(
        items=[ReportResponse.model_validate(r) for r in items],
        total=total,
        page=pagination.page,
        page_size=pagination.page_size,
        total_pages=total_pages,
    )


@router.get("/{report_id}", response_model=ReportResponse)
def get_report_detail(
    report_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db)],
) -> ReportResponse:
    """Retrieve metadata for one report (owner or admin only)."""
    report = get_report_or_404(session, report_id)
    assert_owner_or_admin(report.user_id, current_user)
    return ReportResponse.model_validate(report)


@router.post("/prediction/{prediction_id}/pdf")
def export_prediction_pdf(
    prediction_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db)],
) -> Response:
    """Stream an on-demand ReportLab PDF for a persisted prediction (owner or admin only)."""
    prediction = get_prediction_or_404(session, prediction_id)
    assert_owner_or_admin(prediction.user_id, current_user)
    recs = get_prediction_recommendations(session, prediction.id)
    pdf_bytes = build_prediction_pdf(prediction, recs)
    log_report(
        session,
        user=current_user,
        report_type="single_prediction",
        fmt="pdf",
        prediction_id=prediction.id,
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="prediction-{prediction.id}.pdf"'
        },
    )


@router.get("/predictions/csv")
def export_predictions_csv(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db)],
    severity: str | None = Query(default=None, pattern="^(Slight|Serious|Fatal)$"),
) -> Response:
    """Stream formula-safe CSV of the authenticated user's persisted prediction history."""
    items, _ = list_predictions_for_user(
        session,
        user_id=current_user.id,
        page=1,
        page_size=MAX_PAGE_SIZE,
        severity=severity,
    )
    csv_bytes = build_predictions_csv(items)
    log_report(
        session,
        user=current_user,
        report_type="prediction_history",
        fmt="csv",
        filter_params={"severity": severity} if severity else None,
    )
    return Response(
        content=csv_bytes,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="predictions.csv"'},
    )


@router.post("/admin/model-comparison/pdf")
def export_model_comparison_pdf(
    admin_user: Annotated[User, Depends(require_admin)],
    session: Annotated[Session, Depends(get_db)],
    training_batch_id: Annotated[uuid.UUID | None, Query()] = None,
) -> Response:
    """Stream an on-demand ReportLab PDF of persisted model runs (admin only)."""
    runs, _ = list_model_runs(
        session, page=1, page_size=MAX_PAGE_SIZE, training_batch_id=training_batch_id
    )
    pdf_bytes = build_model_comparison_pdf(runs)
    log_report(
        session,
        user=admin_user,
        report_type="model_comparison",
        fmt="pdf",
        filter_params=(
            {"training_batch_id": str(training_batch_id)} if training_batch_id else None
        ),
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="model-comparison.pdf"'},
    )


@router.get("/admin/model-comparison/csv")
def export_model_comparison_csv(
    admin_user: Annotated[User, Depends(require_admin)],
    session: Annotated[Session, Depends(get_db)],
    training_batch_id: Annotated[uuid.UUID | None, Query()] = None,
) -> Response:
    """Stream formula-safe CSV of persisted model runs (admin only)."""
    runs, _ = list_model_runs(
        session, page=1, page_size=MAX_PAGE_SIZE, training_batch_id=training_batch_id
    )
    csv_bytes = build_model_comparison_csv(runs)
    log_report(
        session,
        user=admin_user,
        report_type="model_comparison",
        fmt="csv",
        filter_params=(
            {"training_batch_id": str(training_batch_id)} if training_batch_id else None
        ),
    )
    return Response(
        content=csv_bytes,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="model-comparison.csv"'},
    )
