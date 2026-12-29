"""Shared pagination, message, health, and error schemas."""

from __future__ import annotations

from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class MessageResponse(BaseModel):
    message: str


class ErrorDetail(BaseModel):
    field: str
    issue: str


class ErrorBody(BaseModel):
    code: str
    message: str
    details: list[ErrorDetail] = Field(default_factory=list)


class ErrorEnvelope(BaseModel):
    error: ErrorBody


class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    total: int = Field(ge=0)
    page: int = Field(ge=1)
    page_size: int = Field(ge=1)
    total_pages: int = Field(ge=0)


class HealthResponse(BaseModel):
    status: str = "ok"
    app_env: str


class ReadinessResponse(BaseModel):
    status: str
    database_connected: bool
    active_model_ready: bool
    model_config = ConfigDict(protected_namespaces=())


class PublicOverviewResponse(BaseModel):
    project_name: str
    pilot_region: str
    pilot_bounds: dict[str, float]
    severity_classes: list[str]
    model_disclaimer: str
    hospital_disclaimer: str
    model_config = ConfigDict(protected_namespaces=())
    meta: dict[str, Any] = Field(default_factory=dict)
