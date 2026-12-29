"""SQLAlchemy 2.0 ORM model for the users table."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, DateTime, Index, String, func, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.audit_log import AuditLog
    from app.models.dataset import Dataset
    from app.models.hospital import Hospital
    from app.models.model_run import ModelRun
    from app.models.prediction import Prediction
    from app.models.report import Report


class User(Base):
    """Registered user or administrator account."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('user', 'admin')", name="ck_users_role"),
        Index("uq_users_email_lower", text("LOWER(email)"), unique=True),
        Index("ix_users_role", "role"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    datasets: Mapped[list[Dataset]] = relationship(
        back_populates="uploader", passive_deletes=True
    )
    model_runs: Mapped[list[ModelRun]] = relationship(
        back_populates="trainer", passive_deletes=True
    )
    predictions: Mapped[list[Prediction]] = relationship(
        back_populates="user", passive_deletes=True
    )
    reports: Mapped[list[Report]] = relationship(
        back_populates="user", passive_deletes=True
    )
    audit_logs: Mapped[list[AuditLog]] = relationship(
        back_populates="actor", passive_deletes=True
    )
    updated_hospitals: Mapped[list[Hospital]] = relationship(
        back_populates="updater", passive_deletes=True
    )
