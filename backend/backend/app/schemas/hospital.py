"""Hospital catalog, recommendation, and admin hospital schemas."""

from __future__ import annotations

import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class HospitalResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    hospital_slug: str
    name: str
    hospital_type: str | None
    address: str | None
    locality: str | None
    city: str
    state: str
    pincode: str | None
    latitude: float
    longitude: float
    phone: str | None
    has_emergency_flag: bool | None
    has_trauma_flag: bool | None
    data_source: str
    last_verified_date: date | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class PublicHospitalPreviewItem(BaseModel):
    """Limited read-only static preview for the public landing page map (OD-03)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    hospital_slug: str
    name: str
    hospital_type: str | None
    locality: str | None
    latitude: float
    longitude: float
    has_emergency_flag: bool | None
    has_trauma_flag: bool | None
    last_verified_date: date | None


class PublicHospitalPreviewResponse(BaseModel):
    items: list[PublicHospitalPreviewItem]
    total_returned: int
    pilot_bounds: dict[str, float]
    disclaimer: str


class HospitalRecommendRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    latitude: float = Field(ge=-90.0, le=90.0)
    longitude: float = Field(ge=-180.0, le=180.0)
    max_radius_km: float = Field(default=10.0, gt=0.0, le=100.0)
    hospital_type: str | None = Field(default=None, max_length=60)
    require_emergency_flag: bool = False
    require_trauma_flag: bool = False
    limit: int = Field(default=5, ge=1, le=32)


class HospitalRecommendationItem(BaseModel):
    rank_order: int = Field(ge=1)
    hospital_id: uuid.UUID
    hospital_slug: str
    name: str
    distance_km: float = Field(ge=0.0)
    distance_method: str = "haversine"
    hospital_type: str | None
    locality: str | None
    address: str | None
    phone: str | None
    has_emergency_flag: bool | None
    has_trauma_flag: bool | None
    latitude: float
    longitude: float
    last_verified_date: date | None


class HospitalRecommendResponse(BaseModel):
    latitude: float
    longitude: float
    within_pilot_bounds: bool
    bounds_warning: str | None
    distance_method: str = "haversine"
    recommendations: list[HospitalRecommendationItem]
    disclaimer: str


class AdminHospitalCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    hospital_slug: str = Field(min_length=2, max_length=100, pattern=r"^[a-z0-9-]+$")
    name: str = Field(min_length=1, max_length=200)
    hospital_type: str | None = Field(default=None, max_length=60)
    address: str | None = None
    locality: str | None = Field(default=None, max_length=120)
    city: str = Field(default="Hyderabad", min_length=1, max_length=80)
    state: str = Field(default="Telangana", min_length=1, max_length=80)
    pincode: str | None = Field(default=None, max_length=15)
    latitude: float = Field(ge=-90.0, le=90.0)
    longitude: float = Field(ge=-180.0, le=180.0)
    phone: str | None = Field(default=None, max_length=40)
    has_emergency_flag: bool | None = None
    has_trauma_flag: bool | None = None
    data_source: str = Field(min_length=1, max_length=200)
    last_verified_date: date | None = None


class AdminHospitalUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=200)
    hospital_type: str | None = Field(default=None, max_length=60)
    address: str | None = None
    locality: str | None = Field(default=None, max_length=120)
    pincode: str | None = Field(default=None, max_length=15)
    latitude: float | None = Field(default=None, ge=-90.0, le=90.0)
    longitude: float | None = Field(default=None, ge=-180.0, le=180.0)
    phone: str | None = Field(default=None, max_length=40)
    has_emergency_flag: bool | None = None
    has_trauma_flag: bool | None = None
    data_source: str | None = Field(default=None, min_length=1, max_length=200)
    last_verified_date: date | None = None
    is_active: bool | None = None
