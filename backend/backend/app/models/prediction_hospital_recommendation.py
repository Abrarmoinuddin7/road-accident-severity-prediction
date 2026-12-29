"""SQLAlchemy 2.0 ORM model for the prediction_hospital_recommendations table."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import REAL, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.hospital import Hospital
    from app.models.prediction import Prediction


class PredictionHospitalRecommendation(Base):
    """Ranked static hospital recommendation linked to a saved prediction."""

    __tablename__ = "prediction_hospital_recommendations"
    __table_args__ = (
        UniqueConstraint("prediction_id", "rank_order", name="uq_pred_hosp_rec_rank"),
        UniqueConstraint(
            "prediction_id", "hospital_id", name="uq_pred_hosp_rec_hospital"
        ),
        CheckConstraint("rank_order >= 1", name="ck_pred_hosp_rec_rank_order_pos"),
        CheckConstraint("distance_km >= 0", name="ck_pred_hosp_rec_distance_nonneg"),
        Index("ix_pred_hosp_rec_hospital_id", "hospital_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    prediction_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "predictions.id",
            name="fk_pred_hosp_rec_prediction_id_predictions",
            ondelete="CASCADE",
        ),
        nullable=False,
    )
    hospital_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "hospitals.id",
            name="fk_pred_hosp_rec_hospital_id_hospitals",
            ondelete="RESTRICT",
        ),
        nullable=False,
    )
    rank_order: Mapped[int] = mapped_column(Integer, nullable=False)
    distance_km: Mapped[float] = mapped_column(REAL, nullable=False)
    distance_method: Mapped[str] = mapped_column(String(30), nullable=False)
    # Unused (NULL) in MVP per OD-04 strict distance-first ranking.
    ranking_score: Mapped[float | None] = mapped_column(REAL, nullable=True)
    filter_snapshot: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    prediction: Mapped[Prediction] = relationship(back_populates="recommendations")
    hospital: Mapped[Hospital] = relationship(back_populates="recommendations")
