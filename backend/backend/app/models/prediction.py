"""SQLAlchemy 2.0 ORM model for the predictions table."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Double,
    ForeignKey,
    Index,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.model_run import ModelRun
    from app.models.prediction_hospital_recommendation import (
        PredictionHospitalRecommendation,
    )
    from app.models.report import Report
    from app.models.user import User


class Prediction(Base):
    """Saved accident severity prediction with local explanation payload."""

    __tablename__ = "predictions"
    __table_args__ = (
        CheckConstraint(
            "latitude BETWEEN -90 AND 90", name="ck_predictions_latitude_range"
        ),
        CheckConstraint(
            "longitude BETWEEN -180 AND 180", name="ck_predictions_longitude_range"
        ),
        CheckConstraint(
            "predicted_severity IN ('Slight', 'Serious', 'Fatal')",
            name="ck_predictions_predicted_severity",
        ),
        Index("ix_predictions_user_created_at", "user_id", text("created_at DESC")),
        Index("ix_predictions_model_run_id", "model_run_id"),
        Index("ix_predictions_predicted_severity", "predicted_severity"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", name="fk_predictions_user_id_users", ondelete="RESTRICT"),
        nullable=False,
    )
    model_run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "model_runs.id",
            name="fk_predictions_model_run_id_model_runs",
            ondelete="RESTRICT",
        ),
        nullable=False,
    )
    input_features: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    latitude: Mapped[float] = mapped_column(Double, nullable=False)
    longitude: Mapped[float] = mapped_column(Double, nullable=False)
    location_label: Mapped[str | None] = mapped_column(String(150), nullable=True)
    predicted_severity: Mapped[str] = mapped_column(String(30), nullable=False)
    class_probabilities: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB, nullable=True
    )
    explanation_payload: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB, nullable=True
    )
    explanation_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    within_pilot_bounds: Mapped[bool] = mapped_column(Boolean, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    user: Mapped[User] = relationship(back_populates="predictions")
    model_run: Mapped[ModelRun] = relationship(back_populates="predictions")
    recommendations: Mapped[list[PredictionHospitalRecommendation]] = relationship(
        back_populates="prediction", passive_deletes=True
    )
    reports: Mapped[list[Report]] = relationship(
        back_populates="prediction", passive_deletes=True
    )
