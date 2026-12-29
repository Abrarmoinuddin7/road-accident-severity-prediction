"""SQLAlchemy 2.0 ORM model for the hospitals table.

Static curated metadata only — no live bed, ICU, or ambulance availability fields.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Double,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.prediction_hospital_recommendation import (
        PredictionHospitalRecommendation,
    )
    from app.models.user import User


class Hospital(Base):
    """Curated static Hyderabad hospital record imported from CSV."""

    __tablename__ = "hospitals"
    __table_args__ = (
        UniqueConstraint("hospital_slug", name="uq_hospitals_hospital_slug"),
        CheckConstraint(
            "latitude BETWEEN -90 AND 90", name="ck_hospitals_latitude_range"
        ),
        CheckConstraint(
            "longitude BETWEEN -180 AND 180", name="ck_hospitals_longitude_range"
        ),
        Index("ix_hospitals_lat_lng", "latitude", "longitude"),
        Index("ix_hospitals_active_type", "is_active", "hospital_type"),
        Index("ix_hospitals_updated_by", "updated_by"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    hospital_slug: Mapped[str] = mapped_column(String(100), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    hospital_type: Mapped[str | None] = mapped_column(String(60), nullable=True)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    locality: Mapped[str | None] = mapped_column(String(120), nullable=True)
    city: Mapped[str] = mapped_column(
        String(80),
        nullable=False,
        default="Hyderabad",
        server_default=text("'Hyderabad'"),
    )
    state: Mapped[str] = mapped_column(
        String(80),
        nullable=False,
        default="Telangana",
        server_default=text("'Telangana'"),
    )
    pincode: Mapped[str | None] = mapped_column(String(15), nullable=True)
    latitude: Mapped[float] = mapped_column(Double, nullable=False)
    longitude: Mapped[float] = mapped_column(Double, nullable=False)
    # Mapped by CSV importer: phone_branch first, else phone_central (first ';' item only);
    # never copy phone_emergency into this field; NULL when both are blank.
    phone: Mapped[str | None] = mapped_column(String(40), nullable=True)
    # Nullable booleans preserve UNKNOWN (NULL) vs verified unavailable (false).
    has_emergency_flag: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    has_trauma_flag: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    data_source: Mapped[str] = mapped_column(String(200), nullable=False)
    last_verified_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true")
    )
    updated_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", name="fk_hospitals_updated_by_users", ondelete="SET NULL"),
        nullable=True,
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

    updater: Mapped[User | None] = relationship(back_populates="updated_hospitals")
    recommendations: Mapped[list[PredictionHospitalRecommendation]] = relationship(
        back_populates="hospital", passive_deletes=True
    )
