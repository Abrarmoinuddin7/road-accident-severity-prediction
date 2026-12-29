"""Read-only analytics aggregation service."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.dataset import Dataset
from app.models.hospital import Hospital
from app.models.model_run import ModelRun
from app.models.prediction import Prediction
from app.models.report import Report
from app.models.user import User


def get_user_summary(session: Session, user_id: uuid.UUID) -> dict[str, Any]:
    """Return personal prediction summary scoped strictly to user_id."""
    total_preds = int(
        session.execute(
            select(func.count(Prediction.id)).where(Prediction.user_id == user_id)
        ).scalar_one()
    )
    severity_rows = session.execute(
        select(Prediction.predicted_severity, func.count(Prediction.id))
        .where(Prediction.user_id == user_id)
        .group_by(Prediction.predicted_severity)
    ).all()
    severity_counts = {sev: int(cnt) for sev, cnt in severity_rows}
    total_reports = int(
        session.execute(
            select(func.count(Report.id)).where(Report.user_id == user_id)
        ).scalar_one()
    )
    return {
        "total_predictions": total_preds,
        "severity_counts": severity_counts,
        "total_reports": total_reports,
    }


def get_admin_overview(session: Session) -> dict[str, Any]:
    """Return system-wide counts from PostgreSQL without exposing user PII or hashes."""
    return {
        "users_total": int(session.execute(select(func.count(User.id))).scalar_one()),
        "users_active": int(
            session.execute(
                select(func.count(User.id)).where(User.is_active.is_(True))
            ).scalar_one()
        ),
        "hospitals_active": int(
            session.execute(
                select(func.count(Hospital.id)).where(Hospital.is_active.is_(True))
            ).scalar_one()
        ),
        "datasets_total": int(
            session.execute(select(func.count(Dataset.id))).scalar_one()
        ),
        "model_runs_total": int(
            session.execute(select(func.count(ModelRun.id))).scalar_one()
        ),
        "predictions_total": int(
            session.execute(select(func.count(Prediction.id))).scalar_one()
        ),
        "reports_total": int(
            session.execute(select(func.count(Report.id))).scalar_one()
        ),
    }
