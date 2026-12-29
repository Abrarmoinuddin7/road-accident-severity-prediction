"""Prediction schemas aligned with the approved 12-feature UK STATS19 core schema."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.core.constants import (
    VALID_JUNCTION_CONTROL_CODES,
    VALID_JUNCTION_DETAIL_HISTORIC_CODES,
    VALID_LIGHT_CODES,
    VALID_ROAD_SURFACE_CODES,
    VALID_ROAD_TYPE_CODES,
    VALID_SPEED_LIMITS_MPH,
    VALID_URBAN_RURAL_CODES,
    VALID_WEATHER_CODES,
)
from app.schemas.hospital import HospitalRecommendationItem


class CoreFeatureInput(BaseModel):
    """Exact 12 core pre-event features approved in docs/feature-schema.md.

    Excludes all leakage columns, UK administrative identifiers, and UK coordinates.
    Hyderabad map coordinates are strictly separate (`LocationInput`).
    """

    model_config = ConfigDict(extra="forbid")

    month: int = Field(ge=1, le=12)
    is_weekend: Literal[0, 1]
    day_of_week: int = Field(ge=1, le=7)
    hour: int = Field(ge=0, le=23)
    weather_conditions: int
    road_surface_conditions: int
    road_type: int
    junction_detail_historic: int
    junction_control: int
    light_conditions: int
    speed_limit: int = Field(description="Posted speed limit strictly in mph.")
    urban_or_rural_area: int

    @field_validator("weather_conditions")
    @classmethod
    def _check_weather(cls, v: int) -> int:
        if v not in VALID_WEATHER_CODES:
            raise ValueError(f"weather_conditions must be one of {sorted(VALID_WEATHER_CODES)}.")
        return v

    @field_validator("road_surface_conditions")
    @classmethod
    def _check_surface(cls, v: int) -> int:
        if v not in VALID_ROAD_SURFACE_CODES:
            raise ValueError(
                f"road_surface_conditions must be one of {sorted(VALID_ROAD_SURFACE_CODES)}."
            )
        return v

    @field_validator("road_type")
    @classmethod
    def _check_road_type(cls, v: int) -> int:
        if v not in VALID_ROAD_TYPE_CODES:
            raise ValueError(f"road_type must be one of {sorted(VALID_ROAD_TYPE_CODES)}.")
        return v

    @field_validator("junction_detail_historic")
    @classmethod
    def _check_junc_detail(cls, v: int) -> int:
        if v not in VALID_JUNCTION_DETAIL_HISTORIC_CODES:
            raise ValueError(
                "junction_detail_historic must be one of "
                f"{sorted(VALID_JUNCTION_DETAIL_HISTORIC_CODES)}."
            )
        return v

    @field_validator("junction_control")
    @classmethod
    def _check_junc_control(cls, v: int) -> int:
        if v not in VALID_JUNCTION_CONTROL_CODES:
            raise ValueError(
                f"junction_control must be one of {sorted(VALID_JUNCTION_CONTROL_CODES)}."
            )
        return v

    @field_validator("light_conditions")
    @classmethod
    def _check_light(cls, v: int) -> int:
        if v not in VALID_LIGHT_CODES:
            raise ValueError(f"light_conditions must be one of {sorted(VALID_LIGHT_CODES)}.")
        return v

    @field_validator("speed_limit")
    @classmethod
    def _check_speed(cls, v: int) -> int:
        if v not in VALID_SPEED_LIMITS_MPH:
            raise ValueError(
                f"speed_limit (mph) must be one of {sorted(VALID_SPEED_LIMITS_MPH)}."
            )
        return v

    @field_validator("urban_or_rural_area")
    @classmethod
    def _check_area(cls, v: int) -> int:
        if v not in VALID_URBAN_RURAL_CODES:
            raise ValueError(
                f"urban_or_rural_area must be one of {sorted(VALID_URBAN_RURAL_CODES)}."
            )
        return v

    @model_validator(mode="after")
    def _check_consistency(self) -> CoreFeatureInput:
        # day_of_week: 1=Sunday, 7=Saturday -> must match is_weekend
        expected_weekend = 1 if self.day_of_week in {1, 7} else 0
        if self.is_weekend != expected_weekend:
            raise ValueError(
                "is_weekend must be 1 for Sunday(1)/Saturday(7) and 0 for Monday(2)-Friday(6)."
            )
        if self.junction_detail_historic == 0 and self.junction_control not in {-1, 0}:
            raise ValueError(
                "junction_control must be -1 (N/A) or 0 when junction_detail_historic is 0."
            )
        return self


class LocationInput(BaseModel):
    """Hyderabad accident coordinates used strictly for Haversine hospital lookup."""

    model_config = ConfigDict(extra="forbid")

    latitude: float = Field(ge=-90.0, le=90.0)
    longitude: float = Field(ge=-180.0, le=180.0)
    location_label: str | None = Field(default=None, max_length=150)


class HospitalFilterInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    max_radius_km: float = Field(default=10.0, gt=0.0, le=100.0)
    hospital_type: str | None = Field(default=None, max_length=60)
    require_emergency_flag: bool = False
    require_trauma_flag: bool = False
    limit: int = Field(default=5, ge=1, le=32)


class PredictionCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    features: CoreFeatureInput
    location: LocationInput
    hospital_filters: HospitalFilterInput = Field(default_factory=HospitalFilterInput)


class PredictionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, protected_namespaces=())

    id: uuid.UUID
    user_id: uuid.UUID
    model_run_id: uuid.UUID
    input_features: dict[str, Any]
    latitude: float
    longitude: float
    location_label: str | None
    predicted_severity: str
    class_probabilities: dict[str, Any] | None
    explanation_payload: dict[str, Any] | None
    explanation_summary: str | None
    within_pilot_bounds: bool
    created_at: datetime
    recommended_hospitals: list[HospitalRecommendationItem] = Field(default_factory=list)


class FormSchemaResponse(BaseModel):
    schema_version: str = "stats19-2022-core-12"
    active_model_ready: bool
    active_model_run_id: uuid.UUID | None = None
    target: str = "collision_severity"
    severity_classes: list[str]
    speed_unit: str = "mph"
    features: list[dict[str, Any]]
    pilot_bounds: dict[str, float]
    model_disclaimer: str
    hospital_disclaimer: str
    model_config = ConfigDict(protected_namespaces=())
