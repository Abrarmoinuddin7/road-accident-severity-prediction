"""On-demand streamed PDF (ReportLab) and CSV report export service (OD-07, OD-09)."""

from __future__ import annotations

import csv
import io
import uuid
from typing import Any

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.constants import HOSPITAL_DISCLAIMER, MODEL_DOMAIN_DISCLAIMER
from app.core.exceptions import NotFoundError
from app.models.model_run import ModelRun
from app.models.prediction import Prediction
from app.models.report import Report
from app.models.user import User
from app.schemas.hospital import HospitalRecommendationItem

_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def sanitize_csv_cell(value: Any) -> str:
    """Neutralize Excel/spreadsheet formula injection on exported CSV text cells."""
    if value is None:
        return ""
    text = str(value)
    if text.startswith(_FORMULA_PREFIXES):
        return f"'{text}"
    return text


def list_reports(
    session: Session,
    *,
    page: int,
    page_size: int,
    user_id: uuid.UUID | None = None,
) -> tuple[list[Report], int]:
    stmt = select(Report)
    count_stmt = select(func.count(Report.id))
    if user_id is not None:
        stmt = stmt.where(Report.user_id == user_id)
        count_stmt = count_stmt.where(Report.user_id == user_id)
    total = int(session.execute(count_stmt).scalar_one())
    items = (
        session.execute(
            stmt.order_by(Report.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        .scalars()
        .all()
    )
    return list(items), total


def get_report_or_404(session: Session, report_id: uuid.UUID) -> Report:
    report = session.get(Report, report_id)
    if report is None:
        raise NotFoundError("Report not found.")
    return report


def log_report(
    session: Session,
    *,
    user: User,
    report_type: str,
    fmt: str,
    prediction_id: uuid.UUID | None = None,
    filter_params: dict[str, Any] | None = None,
) -> Report:
    """Persist report export metadata (`file_path=None` per OD-09 on-demand streaming)."""
    report = Report(
        id=uuid.uuid4(),
        user_id=user.id,
        report_type=report_type,
        format=fmt,
        prediction_id=prediction_id,
        filter_params=filter_params,
        file_path=None,
    )
    session.add(report)
    session.commit()
    session.refresh(report)
    return report


def build_predictions_csv(predictions: list[Prediction]) -> bytes:
    """Generate formula-safe CSV bytes strictly from persisted prediction rows."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "id",
            "created_at",
            "model_run_id",
            "predicted_severity",
            "latitude",
            "longitude",
            "location_label",
            "within_pilot_bounds",
        ]
    )
    for p in predictions:
        writer.writerow(
            [
                sanitize_csv_cell(p.id),
                sanitize_csv_cell(p.created_at.isoformat()),
                sanitize_csv_cell(p.model_run_id),
                sanitize_csv_cell(p.predicted_severity),
                sanitize_csv_cell(p.latitude),
                sanitize_csv_cell(p.longitude),
                sanitize_csv_cell(p.location_label),
                sanitize_csv_cell(p.within_pilot_bounds),
            ]
        )
    return buf.getvalue().encode("utf-8")


def build_model_comparison_csv(model_runs: list[ModelRun]) -> bytes:
    """Generate formula-safe CSV bytes strictly from persisted model_runs rows."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "id",
            "training_batch_id",
            "model_name",
            "model_family",
            "version_label",
            "status",
            "is_active_model",
            "training_duration_sec",
            "f1_macro",
            "accuracy",
        ]
    )
    for run in model_runs:
        metrics = run.evaluation_metrics or {}
        writer.writerow(
            [
                sanitize_csv_cell(run.id),
                sanitize_csv_cell(run.training_batch_id),
                sanitize_csv_cell(run.model_name),
                sanitize_csv_cell(run.model_family),
                sanitize_csv_cell(run.version_label),
                sanitize_csv_cell(run.status),
                sanitize_csv_cell(run.is_active_model),
                sanitize_csv_cell(run.training_duration_sec),
                sanitize_csv_cell(metrics.get("f1_macro")),
                sanitize_csv_cell(metrics.get("accuracy")),
            ]
        )
    return buf.getvalue().encode("utf-8")


def build_prediction_pdf(
    prediction: Prediction, recommendations: list[HospitalRecommendationItem]
) -> bytes:
    """Stream an honest ReportLab PDF strictly from a persisted prediction record."""
    buf = io.BytesIO()
    pdf = canvas.Canvas(buf, pagesize=letter)
    y = 750

    pdf.setFont("Helvetica-Bold", 14)
    pdf.drawString(50, y, "Road Accident Severity Prediction Report")
    y -= 24

    pdf.setFont("Helvetica", 10)
    lines = [
        f"Prediction ID: {prediction.id}",
        f"Created At (UTC): {prediction.created_at.isoformat()}",
        f"Model Run ID: {prediction.model_run_id}",
        f"Predicted Severity: {prediction.predicted_severity}",
        f"Accident Coordinates: {prediction.latitude:.6f}, {prediction.longitude:.6f}",
        f"Within OD-08 Pilot Rectangle: {prediction.within_pilot_bounds}",
    ]
    if prediction.location_label:
        lines.append(f"Location Label: {prediction.location_label}")
    if prediction.explanation_summary:
        lines.append(f"Explanation Summary: {prediction.explanation_summary[:110]}")

    for line in lines:
        pdf.drawString(50, y, line)
        y -= 16

    y -= 10
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(50, y, "Linked Static Hospital Recommendations")
    y -= 18
    pdf.setFont("Helvetica", 9)
    if not recommendations:
        pdf.drawString(50, y, "No linked hospital recommendations stored for this prediction.")
        y -= 14
    else:
        for rec in recommendations[:10]:
            pdf.drawString(
                50,
                y,
                f"#{rec.rank_order} {rec.name[:55]} — {rec.distance_km:.2f} km (Haversine)",
            )
            y -= 14

    y -= 18
    pdf.setFont("Helvetica-Oblique", 8)
    pdf.drawString(50, y, MODEL_DOMAIN_DISCLAIMER[:105])
    y -= 12
    pdf.drawString(50, y, HOSPITAL_DISCLAIMER[:105])

    pdf.showPage()
    pdf.save()
    return buf.getvalue()


def build_model_comparison_pdf(model_runs: list[ModelRun]) -> bytes:
    """Stream an honest ReportLab PDF comparison table strictly from persisted model_runs."""
    buf = io.BytesIO()
    pdf = canvas.Canvas(buf, pagesize=letter)
    y = 750

    pdf.setFont("Helvetica-Bold", 14)
    pdf.drawString(50, y, "Model Comparison Report")
    y -= 24

    pdf.setFont("Helvetica", 9)
    if not model_runs:
        pdf.drawString(50, y, "No model runs recorded in the database yet.")
    else:
        for run in model_runs[:35]:
            metrics = run.evaluation_metrics or {}
            f1 = metrics.get("f1_macro", "N/A")
            acc = metrics.get("accuracy", "N/A")
            pdf.drawString(
                50,
                y,
                f"{run.model_name} ({run.version_label}) | status={run.status} | "
                f"active={run.is_active_model} | f1_macro={f1} | accuracy={acc}",
            )
            y -= 14
            if y < 60:
                pdf.showPage()
                y = 750
                pdf.setFont("Helvetica", 9)

    pdf.showPage()
    pdf.save()
    return buf.getvalue()
