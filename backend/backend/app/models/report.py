"""SQLAlchemy 2.0 ORM model for the reports table."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, func, text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.prediction import Prediction
    from app.models.user import User


class Report(Base):
    """Audit metadata for on-demand streamed PDF and CSV report exports (OD-09)."""

    __tablename__ = "reports"
    __table_args__ = (
        CheckConstraint(
            "report_type IN ('single_prediction', 'prediction_history', "
            "'model_comparison', 'dataset_summary')",
            name="ck_reports_report_type",
        ),
        CheckConstraint("format IN ('pdf', 'csv')", name="ck_reports_format"),
        # Deliberately NO CHECK requiring prediction_id NOT NULL for single_prediction,
        # because OD-05 hard-deleting a prediction sets prediction_id to NULL via ON DELETE SET NULL.
        Index("ix_reports_user_created_at", "user_id", text("created_at DESC")),
        Index("ix_reports_prediction_id", "prediction_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", name="fk_reports_user_id_users", ondelete="RESTRICT"),
        nullable=False,
    )
    report_type: Mapped[str] = mapped_column(String(40), nullable=False)
    format: Mapped[str] = mapped_column(String(10), nullable=False)
    prediction_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "predictions.id",
            name="fk_reports_prediction_id_predictions",
            ondelete="SET NULL",
        ),
        nullable=True,
    )
    filter_params: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    # Always NULL in MVP (OD-09 streamed on demand).
    file_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    user: Mapped[User] = relationship(back_populates="reports")
    prediction: Mapped[Prediction | None] = relationship(back_populates="reports")
