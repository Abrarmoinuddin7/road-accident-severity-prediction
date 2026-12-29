"""SQLAlchemy 2.0 ORM model for the datasets table."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    BigInteger,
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
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.model_run import ModelRun
    from app.models.user import User


class Dataset(Base):
    """Metadata and schema diagnostics for uploaded accident CSV datasets."""

    __tablename__ = "datasets"
    __table_args__ = (
        CheckConstraint(
            "status IN ('uploaded', 'validated', 'ready', 'error', 'archived')",
            name="ck_datasets_status",
        ),
        CheckConstraint("file_size_bytes >= 0", name="ck_datasets_file_size_nonneg"),
        CheckConstraint(
            "row_count IS NULL OR row_count >= 0", name="ck_datasets_row_count_nonneg"
        ),
        CheckConstraint(
            "column_count IS NULL OR column_count >= 0",
            name="ck_datasets_column_count_nonneg",
        ),
        Index(
            "uq_datasets_single_active",
            "is_active",
            unique=True,
            postgresql_where=text("is_active = true"),
        ),
        Index("ix_datasets_uploaded_by", "uploaded_by"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_region: Mapped[str | None] = mapped_column(String(100), nullable=True)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    row_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    column_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    schema_summary: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    column_mapping: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    severity_mapping: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB, nullable=True
    )
    status: Mapped[str] = mapped_column(String(30), nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    uploaded_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", name="fk_datasets_uploaded_by_users", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    uploader: Mapped[User | None] = relationship(back_populates="datasets")
    model_runs: Mapped[list[ModelRun]] = relationship(
        back_populates="dataset", passive_deletes=True
    )
