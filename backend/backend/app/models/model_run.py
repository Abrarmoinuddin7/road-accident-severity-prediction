"""SQLAlchemy 2.0 ORM model for the model_runs table."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, REAL, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.dataset import Dataset
    from app.models.prediction import Prediction
    from app.models.user import User


class ModelRun(Base):
    """Training run metadata, evaluation outputs, and artifact paths per model."""

    __tablename__ = "model_runs"
    __table_args__ = (
        CheckConstraint(
            "model_family IN ('sklearn', 'tensorflow')",
            name="ck_model_runs_model_family",
        ),
        CheckConstraint(
            "status IN ('queued', 'running', 'completed', 'failed')",
            name="ck_model_runs_status",
        ),
        Index(
            "uq_model_runs_single_active",
            "is_active_model",
            unique=True,
            postgresql_where=text("is_active_model = true"),
        ),
        Index("ix_model_runs_dataset_id", "dataset_id"),
        Index("ix_model_runs_training_batch_id", "training_batch_id"),
        Index("ix_model_runs_trained_by", "trained_by"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "datasets.id", name="fk_model_runs_dataset_id_datasets", ondelete="RESTRICT"
        ),
        nullable=False,
    )
    training_batch_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), nullable=False
    )
    model_name: Mapped[str] = mapped_column(String(60), nullable=False)
    model_family: Mapped[str] = mapped_column(String(30), nullable=False)
    version_label: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[str] = mapped_column(String(25), nullable=False)
    random_seed: Mapped[int] = mapped_column(Integer, nullable=False)
    hyperparameters: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    preprocessing_config: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB, nullable=True
    )
    evaluation_metrics: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB, nullable=True
    )
    confusion_matrix: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB, nullable=True
    )
    global_feature_importance: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB, nullable=True
    )
    training_duration_sec: Mapped[float | None] = mapped_column(REAL, nullable=True)
    artifact_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    preprocessor_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    is_active_model: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    trained_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", name="fk_model_runs_trained_by_users", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    dataset: Mapped[Dataset] = relationship(back_populates="model_runs")
    trainer: Mapped[User | None] = relationship(back_populates="model_runs")
    predictions: Mapped[list[Prediction]] = relationship(
        back_populates="model_run", passive_deletes=True
    )
